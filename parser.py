"""
题库解析脚本：从 .docx 文件中提取所有单选题，输出 questions.json。

用法：
    python parser.py

输出：
    questions.json — 每道题包含 id、question、options、answer、explanation 字段。
"""

import re
import json
import sys
from pathlib import Path
from docx import Document

# Windows 终端 GBK 兼容
sys.stdout.reconfigure(encoding='utf-8') if hasattr(sys.stdout, 'reconfigure') else None


def find_docx_files(folder="."):
    """返回文件夹下所有 .docx 文件路径（排除 ~$ 临时文件）。"""
    root = Path(folder)
    return sorted(
        p for p in root.glob("*.docx")
        if not p.name.startswith("~$")
    )


def parse_docx(filepath):
    """
    解析单个 .docx，返回题目列表。

    文档格式（每道题）：
        1. (单选题) 题干文字...
        A. 选项A
        B. 选项B
        C. 选项C
        D. 选项D
        正确答案：B
        ────...（分隔线，忽略）
    """
    doc = Document(str(filepath))
    questions = []
    current = None

    for p in doc.paragraphs:
        text = p.text.strip()
        if not text:
            continue

        # 检测题干：N. (单选题) ...
        qm = re.match(r'^(\d+)\.\s*\(单选题\)\s*(.+)', text)
        if qm:
            if current:
                questions.append(current)
            current = {
                'id': int(qm.group(1)),
                'question': qm.group(2).strip(),
                'options': [],
                'answer': '',
                'explanation': ''
            }
            continue

        # 检测选项：A. ... / B. ... 等（支持 A-E）
        om = re.match(r'^([A-E])\.\s*(.+)', text)
        if om and current:
            current['options'].append({
                'label': om.group(1),
                'text': om.group(2).strip()
            })
            continue

        # 检测答案：正确答案：X
        am = re.match(r'^正确答案：([A-E])$', text)
        if am and current:
            current['answer'] = am.group(1)
            continue

        # 分隔线，跳过
        if text.startswith('─'):
            continue

    # 最后一道题
    if current:
        questions.append(current)

    return questions


def validate(questions):
    """校验解析结果：打印缺失字段的题号。"""
    issues = []
    for q in questions:
        if not q['options']:
            issues.append(f"  ID {q['id']}: 无选项")
        if not q['answer']:
            issues.append(f"  ID {q['id']}: 无答案")
        if q['answer'] and q['answer'] not in [o['label'] for o in q['options']]:
            issues.append(f"  ID {q['id']}: 答案 '{q['answer']}' 不在选项中")
    if issues:
        print("[WARN] 解析问题：")
        for s in issues:
            print(s)
    else:
        print("[OK] 全部题目校验通过")
    return len(issues) == 0


def main():
    docx_files = find_docx_files()
    if not docx_files:
        print("未找到 .docx 文件。请将题库文件放在本脚本所在目录。")
        return

    all_questions = []
    for fp in docx_files:
        qs = parse_docx(fp)
        print(f"从 {fp.name} 提取 {len(qs)} 道题")
        all_questions.extend(qs)

    # 按 ID 排序
    all_questions.sort(key=lambda q: q['id'])

    validate(all_questions)

    out = Path(__file__).parent / 'questions.json'
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(all_questions, f, ensure_ascii=False, indent=2)

    print(f"\n已写入 {out}  ({len(all_questions)} 道题)")


if __name__ == '__main__':
    main()
