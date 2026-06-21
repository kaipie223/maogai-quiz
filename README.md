# 毛概刷题系统

本地 Web 刷题工具，专为「毛泽东思想和中国特色社会主义理论体系概论」课程设计，支持三种练习模式。

## 功能

| 模式 | 说明 |
|------|------|
| 📖 **常规练习** | 题库随机打乱，逐题作答，即时反馈正误 + 展示解析，答错自动记入错题本 |
| 📕 **错题重练** | 专门练习错题本中的题目，答对后可移出错题本 |
| 📝 **百题模拟** | 随机抽取 100 题生成试卷，统一交卷评分，列出全部错题及答案解析 |

## 快速开始

### 1. 环境要求

- Python 3.9+
- 依赖安装：

```bash
pip install -r requirements.txt
```

### 2. 解析题库（如已有 questions.json 可跳过）

将 `.docx` 题库文件放在项目根目录，然后运行：

```bash
python parser.py
```

> 文档格式要求：题号. (单选题) 题干 → A/B/C/D 选项 → 正确答案：X → 分隔线。详情见 parser.py 注释。

### 3. 启动答题界面

```bash
streamlit run app.py
```

浏览器打开 `http://localhost:8501` 即可使用。

## 项目结构

```
├── parser.py          # 题库解析脚本（.docx → questions.json）
├── app.py             # Streamlit 答题界面
├── questions.json     # 结构化题库（591 道单选题，含解析）
├── mistakes.json      # 错题本（运行时自动生成）
├── requirements.txt   # Python 依赖
└── README.md
```

## 题库说明

- 全部为单选题，共 591 道
- 每题含：题目 ID、题干、选项（A-D，少量含 E）、正确答案、解析
- 如解析有误，可直接编辑 `questions.json` 中对应题目的 `explanation` 字段

## 自定义

- 如需用自己的题库，按 `parser.py` 中注释的格式准备 `.docx` 文件，重新运行解析即可
- 百题模拟的题目数量可修改 `app.py` 中 `page_exam()` 函数内的 `100` 为任意数字
