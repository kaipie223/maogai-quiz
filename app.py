"""
毛概刷题系统 — 本地 Web 答题界面 (Streamlit)

用法：
    streamlit run app.py

功能：
    - 常规练习：随机抽题单题作答，即时反馈，错题自动记录
    - 错题重练：专门练习错题本中的题目，答对可移除
    - 百题模拟：随机生成 100 题试卷，统一交卷评分
"""

import json
import random
import sys
from pathlib import Path

import streamlit as st

# ── 文件路径 ──────────────────────────────────────────────

BASE = Path(__file__).parent
QUESTIONS_FILE = BASE / 'questions.json'
MISTAKES_FILE = BASE / 'mistakes.json'

# ── 数据读写 ──────────────────────────────────────────────

def load_questions():
    with open(QUESTIONS_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)

def load_mistakes():
    if not MISTAKES_FILE.exists():
        return []
    with open(MISTAKES_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)

def save_mistakes(ids):
    with open(MISTAKES_FILE, 'w', encoding='utf-8') as f:
        json.dump(ids, f, ensure_ascii=False, indent=2)

def get_question_by_id(qid, questions):
    for q in questions:
        if q['id'] == qid:
            return q
    return None

# ── 初始化 session_state ──────────────────────────────────

def reset_normal():
    qs = load_questions()
    ids = [q['id'] for q in qs]
    random.shuffle(ids)
    st.session_state.shuffled_ids = ids
    st.session_state.q_idx = 0
    st.session_state.submitted = False
    st.session_state.last_answer = None
    st.session_state.reshuffle_confirm = False

def reset_exam():
    st.session_state.exam_generated = False
    st.session_state.exam_questions = []
    st.session_state.exam_answers = {}
    st.session_state.exam_scored = False
    st.session_state.exam_score = 0
    st.session_state.exam_wrong = []

def init_session():
    defaults = {
        'mode': 'normal',
        'shuffled_ids': [],
        'q_idx': 0,
        'submitted': False,
        'last_answer': None,
        'feedback_correct': False,
        'reshuffle_confirm': False,
        'mistake_ids': [],
        'mistake_idx': 0,
        'mistake_submitted': False,
        'mistake_correct': False,
        'exam_generated': False,
        'exam_questions': [],
        'exam_answers': {},
        'exam_scored': False,
        'exam_score': 0,
        'exam_wrong': [],
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

# ── 通用组件 ──────────────────────────────────────────────

def show_question(q, key_prefix="", disabled=False):
    """展示一道题的题干和选项，返回所选答案的 label（如 A/B/C/D）。"""
    st.markdown(f"### {q['id']}. {q['question']}")
    labels = [o['label'] for o in q['options']]
    texts = [f"{o['label']}. {o['text']}" for o in q['options']]
    pick = st.radio(
        "请选择答案：",
        labels,
        format_func=lambda x: texts[labels.index(x)],
        key=f"{key_prefix}radio_{q['id']}",
        index=None,
        disabled=disabled,
    )
    return pick

def feedback_box(is_correct, correct_label, explanation=""):
    """显示答题反馈。"""
    if is_correct:
        st.success("✓ 回答正确！")
    else:
        st.error(f"✗ 回答错误。正确答案是 **{correct_label}**")
    if explanation:
        st.info(f"**解析：** {explanation}")
    else:
        st.info("**解析：** 暂无解析（题目来源未提供）。")

def record_mistake(qid):
    """记录到错题本（去重）。"""
    mids = load_mistakes()
    if qid not in mids:
        mids.append(qid)
        save_mistakes(mids)
        st.session_state.mistake_ids = mids

def remove_mistake(qid):
    mids = load_mistakes()
    if qid in mids:
        mids.remove(qid)
        save_mistakes(mids)
        st.session_state.mistake_ids = mids

# ── 页面：常规练习 ────────────────────────────────────────

def page_normal():
    st.header("📖 常规练习")

    qs = load_questions()
    if not qs:
        st.warning("题库为空，请先运行 parser.py 生成 questions.json。")
        return

    # 确保初始状态
    if not st.session_state.shuffled_ids:
        reset_normal()

    total = len(st.session_state.shuffled_ids)
    idx = st.session_state.q_idx

    if idx >= total:
        st.success("🎉 全部题目已刷完！")
        if not st.session_state.reshuffle_confirm:
            if st.button("🔁 重新开始"):
                st.session_state.reshuffle_confirm = True
                st.rerun()
        else:
            st.warning("⚠️ 确定要重新开始吗？进度将清零。")
            cc1, cc2 = st.columns(2)
            with cc1:
                if st.button("✅ 确认重新开始", type="primary"):
                    reset_normal()
                    st.rerun()
            with cc2:
                if st.button("❌ 取消"):
                    st.session_state.reshuffle_confirm = False
                    st.rerun()
        return

    qid = st.session_state.shuffled_ids[idx]
    q = get_question_by_id(qid, qs)
    if not q:
        st.error(f"题目 ID={qid} 未找到。")
        return

    st.progress(idx / total, f"进度：{idx + 1} / {total}")

    # 未提交 → 正常答题
    if not st.session_state.submitted:
        pick = show_question(q, key_prefix="normal_")
        if st.button("提交答案", type="primary", disabled=(pick is None)):
            correct = (pick == q['answer'])
            st.session_state.submitted = True
            st.session_state.last_answer = pick
            if not correct:
                record_mistake(qid)
            st.session_state.feedback_correct = correct
            st.rerun()

    # 已提交 → 显示反馈
    else:
        show_question(q, key_prefix="normal_", disabled=True)
        correct = st.session_state.feedback_correct
        feedback_box(correct, q['answer'], q.get('explanation', ''))

        c1, c2 = st.columns(2)
        with c1:
            if st.button("➡ 下一题"):
                st.session_state.q_idx += 1
                st.session_state.submitted = False
                st.session_state.last_answer = None
                st.rerun()
        with c2:
            if not st.session_state.reshuffle_confirm:
                if st.button("🔀 打乱重来"):
                    st.session_state.reshuffle_confirm = True
                    st.rerun()
            else:
                st.warning("⚠️ 当前进度将丢失，确定要打乱重来吗？")
                cc1, cc2 = st.columns(2)
                with cc1:
                    if st.button("✅ 确认打乱", type="primary"):
                        reset_normal()
                        st.rerun()
                with cc2:
                    if st.button("❌ 取消"):
                        st.session_state.reshuffle_confirm = False
                        st.rerun()

# ── 页面：错题重练 ────────────────────────────────────────

def page_mistakes():
    st.header("📕 错题重练")

    mids = load_mistakes()
    qs = load_questions()

    if not mids:
        st.success("🎉 错题本为空，继续保持！")
        # 显示错题本统计
        return

    # 筛选出错题
    mistake_qs = [q for q in qs if q['id'] in mids]
    if not mistake_qs:
        st.warning("错题本中有记录，但题库中未找到对应题目。")
        if st.button("清空错题本"):
            save_mistakes([])
            st.rerun()
        return

    total = len(mistake_qs)
    idx = st.session_state.mistake_idx
    if idx >= total:
        idx = 0
        st.session_state.mistake_idx = 0

    st.progress(idx / total, f"错题进度：{idx + 1} / {total}")
    st.caption(f"错题本共 {total} 道题")

    q = mistake_qs[idx]

    if not st.session_state.mistake_submitted:
        pick = show_question(q, key_prefix="mistake_")
        if st.button("提交答案", type="primary", disabled=(pick is None), key="mistake_submit"):
            correct = (pick == q['answer'])
            st.session_state.mistake_submitted = True
            st.session_state.mistake_correct = correct
            st.session_state.mistake_pick = pick
            st.rerun()

    else:
        show_question(q, key_prefix="mistake_", disabled=True)
        correct = st.session_state.mistake_correct
        feedback_box(correct, q['answer'], q.get('explanation', ''))

        if correct:
            st.info("答对了！是否将此题移出错题本？")
            if st.button("✅ 移出错题本", key="remove_mistake"):
                remove_mistake(q['id'])
                st.session_state.mistake_submitted = False
                if st.session_state.mistake_idx >= len(mistake_qs) - 1:
                    st.session_state.mistake_idx = 0
                st.rerun()

        c1, c2 = st.columns(2)
        with c1:
            if st.button("➡ 下一题", key="mistake_next"):
                st.session_state.mistake_idx += 1
                st.session_state.mistake_submitted = False
                st.rerun()
        with c2:
            # 如果是最后一题且已经提交
            pass

# ── 页面：百题模拟 ────────────────────────────────────────

def page_exam():
    st.header("📝 百题模拟卷")

    qs = load_questions()
    if len(qs) < 100:
        st.warning(f"题库只有 {len(qs)} 道题，不足 100 题。")
        return

    # 未生成试卷
    if not st.session_state.exam_generated:
        st.markdown("从题库中随机抽取 **100 道题**，统一作答后交卷评分。")
        if st.button("🎲 生成试卷", type="primary"):
            picked = random.sample([q['id'] for q in qs], 100)
            st.session_state.exam_questions = picked
            st.session_state.exam_answers = {}
            st.session_state.exam_generated = True
            st.session_state.exam_scored = False
            st.rerun()
        return

    # 已生成试卷，未交卷
    exam_qs = [get_question_by_id(qid, qs) for qid in st.session_state.exam_questions]
    exam_qs = [q for q in exam_qs if q]

    if not st.session_state.exam_scored:
        answered = len(st.session_state.exam_answers)
        st.progress(answered / 100, f"已作答：{answered} / 100")

        # 收集所有答案
        for i, q in enumerate(exam_qs):
            st.markdown(f"**{i + 1}. {q['question']}**")
            labels = [o['label'] for o in q['options']]
            texts = [f"{o['label']}. {o['text']}" for o in q['options']]
            prev = st.session_state.exam_answers.get(str(q['id']), None)
            idx_default = labels.index(prev) if prev in labels else None
            pick = st.radio(
                f"exam_q_{q['id']}",
                labels,
                format_func=lambda x: texts[labels.index(x)],
                key=f"exam_radio_{q['id']}",
                index=idx_default,
                label_visibility="collapsed"
            )
            if pick:
                st.session_state.exam_answers[str(q['id'])] = pick
            st.markdown("---")

        # 交卷按钮
        c1, c2 = st.columns(2)
        with c1:
            if st.button("📩 交卷评分", type="primary"):
                # 评分
                score = 0
                wrong = []
                for q in exam_qs:
                    user_ans = st.session_state.exam_answers.get(str(q['id']), '')
                    if user_ans == q['answer']:
                        score += 1
                    else:
                        wrong.append({
                            'id': q['id'],
                            'question': q['question'],
                            'your_answer': user_ans or '(未作答)',
                            'correct_answer': q['answer'],
                            'options': q['options'],
                            'explanation': q.get('explanation', ''),
                        })
                st.session_state.exam_score = score
                st.session_state.exam_wrong = wrong
                st.session_state.exam_scored = True
                st.rerun()
        with c2:
            if st.button("🔄 重新生成"):
                reset_exam()
                st.rerun()

    # 已交卷 → 显示成绩
    else:
        score = st.session_state.exam_score
        wrong = st.session_state.exam_wrong

        # 成绩展示
        pct = score / 1.0  # 百分制（每题1分）
        if pct >= 90:
            st.success(f"## 🏆 你的得分：{score} / 100 分")
        elif pct >= 70:
            st.info(f"## 📊 你的得分：{score} / 100 分")
        else:
            st.warning(f"## 📉 你的得分：{score} / 100 分")

        # 错题详情
        if wrong:
            st.markdown("---")
            st.subheader(f"❌ 错题列表（共 {len(wrong)} 题）")
            for i, w in enumerate(wrong, 1):
                with st.expander(f"{i}. {w['question'][:80]}..."):
                    st.markdown(f"**题目：** {w['question']}")
                    for o in w['options']:
                        st.markdown(f"- {o['label']}. {o['text']}")
                    st.markdown(f"**你的答案：** {w['your_answer']}")
                    st.markdown(f"**正确答案：** {w['correct_answer']}")
                    exp = w.get('explanation', '暂无解析')
                    st.info(f"**解析：** {exp}")
                    # 加入错题本
                    if st.button(f"➕ 加入错题本", key=f"add_mistake_{w['id']}"):
                        record_mistake(w['id'])
                        st.success("已加入错题本")
        else:
            st.balloons()
            st.success("🎉 全部正确，满分通过！")

        if st.button("🔄 重做一张新卷"):
            reset_exam()
            st.rerun()

# ── 主入口 ────────────────────────────────────────────────

def inject_css():
    """注入全局样式：放大选项字体。"""
    st.markdown("""
    <style>
    div[data-testid="stRadio"] label p {
        font-size: 1.15rem !important;
    }
    </style>
    """, unsafe_allow_html=True)

def main():
    st.set_page_config(
        page_title="毛概刷题系统",
        page_icon="📚",
        layout="wide",
    )

    inject_css()
    init_session()

    # 侧边栏
    with st.sidebar:
        st.title("📚 毛概刷题")

        # 统计
        qs = load_questions()
        mids = load_mistakes()
        st.metric("题库总量", len(qs))
        st.metric("错题本", len(mids))

        st.divider()

        # 模式切换
        modes = {
            'normal': '📖 常规练习',
            'mistakes': '📕 错题重练',
            'exam': '📝 百题模拟',
        }
        mode = st.radio(
            "选择模式",
            list(modes.keys()),
            format_func=lambda x: modes[x],
            key="mode_selector"
        )

        if mode != st.session_state.mode:
            st.session_state.mode = mode
            # 切换模式时重置子状态
            if mode == 'normal':
                reset_normal()
            elif mode == 'mistakes':
                st.session_state.mistake_idx = 0
                st.session_state.mistake_submitted = False
            st.rerun()

    # 页面路由
    if st.session_state.mode == 'normal':
        page_normal()
    elif st.session_state.mode == 'mistakes':
        page_mistakes()
    elif st.session_state.mode == 'exam':
        page_exam()

    # 页脚
    st.sidebar.divider()
    clear_key = "clear_mistakes_confirm"
    if clear_key not in st.session_state:
        st.session_state[clear_key] = False
    if not st.session_state[clear_key]:
        if st.sidebar.button("🗑 清空错题本"):
            st.session_state[clear_key] = True
            st.rerun()
    else:
        st.sidebar.warning("确定要清空全部错题吗？")
        sc1, sc2 = st.sidebar.columns(2)
        with sc1:
            if st.button("✅ 确认清空", key="confirm_clear_mistakes"):
                save_mistakes([])
                st.session_state.mistake_ids = []
                st.session_state[clear_key] = False
                st.sidebar.success("已清空")
                st.rerun()
        with sc2:
            if st.button("❌ 取消", key="cancel_clear_mistakes"):
                st.session_state[clear_key] = False
                st.rerun()


if __name__ == '__main__':
    main()
