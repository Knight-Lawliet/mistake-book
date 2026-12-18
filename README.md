# 错题集生成器 · AI 错题整理与自动排版

> 拍下错题，交给 AI，一键排成一本可打印、可重做的错题集 —— **不限于管综，任何试卷、任何科目都能用**。

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Playwright](https://img.shields.io/badge/Playwright-Chromium-2EAD33?logo=playwright&logoColor=white)](https://playwright.dev/python/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## 这是什么

一套通用的「错题 → 错题集」工具链，适用于考研各科、四六级、法考、CPA、期末、竞赛等任何笔试：

1. **上传错题照片**：把批改过的试卷、练习册、错题本拍下来；
2. **AI 提取成结构化数据**：按 [`prompts/01-extract-questions.md`](prompts/01-extract-questions.md) 的提示词，多模态 AI 判断哪些是错题，逐题抄录题干、材料、选项、表格、图形，按试卷实际结构划分板块并标注题型 / 考点，输出一份**试卷 JSON**；
3. **AI 写答案解析（可选）**：按 [`prompts/02-write-answers.md`](prompts/02-write-answers.md) 让 AI 逐题写「答案 + 要点 + 解析 + 通法 + 示意图」，写回题目；
4. **一键排版**：`tools/book.py` 把 JSON 排成 A4 错题集 PDF——封面、目录、错题地图、错题索引、分板块题卡（留白重做），**不含答案**。

仓库内置 **199 管综 2017–2025 五年 133 题** 的示例数据（`papers/guanzong-*.json`）与成品预览；`legacy/guanzong/` 额外保留了管综精修版脚本（合订做题版、答案册、黑白打印装订版）。

## 成品预览（示例：管综）

| 封面（任意科目自动生成） | 题卡：选择题 / 条件题 / 材料题组 |
|---|---|
| ![封面](docs/preview/year-cover.png) | ![题卡](docs/preview/workbook-page.png) |

| 答案册（详解 + 通法，管综精修版） | 黑白打印成册版（双面装订，管综精修版） |
|---|---|
| ![答案册](docs/preview/answer-key-page.png) | ![黑白版](docs/preview/bw-page.png) |

## 工作流

```mermaid
flowchart LR
  A[错题照片<br/>任意考试 / 科目] --> B["AI 提取<br/>prompts/01-extract-questions.md"]
  B --> C["papers/&lt;名字&gt;.json"]
  C --> D["AI 写解析（可选）<br/>prompts/02-write-answers.md"]
  C --> E["排版 tools/book.py"]
  D --> E
  E --> F["dist/&lt;书名&gt;.pdf"]
```

## 支持的内容形态

与科目无关，`tools/book.py` 只认字段：

| 形态 | 写法 | 排版效果 |
|---|---|---|
| 单项选择题 | `options`（2–8 个）+ `optcols` | 自动加 A/B/C… 字母，可按 1–5 列排 |
| 多项选择 / 判断 | 同上（选项数任意） | 同上 |
| 条件 / 分项题 | `conds` | 渲染成（1）（2）… 条件块 |
| 材料 + 提问 | `stem`（多段数组）+ `ask` | 材料分段，提问单独加粗 |
| 共用材料题组 | `shared` + `subs` | 一张题组卡，多个小题各自带重做栏 |
| 填空 / 简答 / 论述 | 不写 `options` | 无选项无涂点，只留重做 / 订正栏 |
| 表格 / 图形 | `extra`（HTML 表格）/ `fig`（内联 SVG） | 表格、示意图直接排进题卡 |
| 板块统一说明 | `section.rule` | 板块开头放 A–E 定义、评分说明等 |

每道题下方都有「重做答案 / 日期 / 用时 / 错因（概念·方法·计算·审题·速度·蒙猜）/ 订正」栏；可用 `--no-redo` 关掉。

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt
playwright install chromium

# 2. 字体（装进系统字体目录，或用 GZ_FONT_DIR 指向字体所在目录）
#    需要 Noto Serif SC、Noto Sans SC（可变字体 TTF）与 Source Han Sans CN（页脚用）

# 3. 生成（以内置的 2025 管综示例为例）
python tools/book.py --paper guanzong-2025     # -> dist/2025管综错题集.pdf
python tools/check.py                          # 校验 papers/ 下全部试卷 JSON
```

也可 `make book PAPER=guanzong-2025`、`make check`。

可选环境变量：

| 变量 | 作用 |
|---|---|
| `GZ_FONT_DIR` | 字体目录（默认 `C:/Windows/Fonts`） |
| `GZ_CHROMIUM` | 指定本机已有的 Chromium 可执行文件（默认用 `playwright install` 的浏览器） |

## 用 AI 整理自己的错题（任意科目）

1. **拍照**：把错题按题号顺序拍清楚（照片只留在本地，`photos/` 已加入 `.gitignore`）。
2. **提取**：打开任意支持图片的多模态 AI，复制 [`prompts/01-extract-questions.md`](prompts/01-extract-questions.md) 的提示词，上传照片，告诉 AI 科目 / 试卷来源，得到试卷 JSON，保存为 `papers/my-paper.json`。
3. **写解析（可选）**：用 [`prompts/02-write-answers.md`](prompts/02-write-answers.md) 让 AI 逐题写答案与解析，填进各题的 `answer` 字段。
4. **自检**：`python tools/check.py papers/my-paper.json`。
5. **出书**：`python tools/book.py --paper my-paper` → `dist/<书名>.pdf`，打印即可。

## 仓库结构

```text
.
├─ prompts/                    AI 提示词：提取错题（任意科目）、写答案解析
├─ papers/                     通用试卷 JSON（内置示例：guanzong-2017 … 2025）
├─ tools/
│  ├─ book.py                  通用错题集生成器：任意试卷 JSON → A4 错题集 PDF
│  ├─ check.py                 试卷 JSON 自检
│  └─ paths.py                 路径与字体配置（环境变量可覆盖）
├─ docs/
│  ├─ paper-format.md          试卷 JSON 字段说明
│  └─ preview/                 README 预览图
├─ legacy/guanzong/            管综精修版（专用脚本，见下）
├─ build/                      中间产物（HTML、pass1 PDF，不入库）
├─ dist/                       成品 PDF（不入库）
└─ photos/                     原始错题照片（不入库）
```

## 试卷 JSON 格式

一份试卷 = 一个 JSON 文件，字段说明与示例见 [`docs/paper-format.md`](docs/paper-format.md)。最小结构：

```json
{
  "title": "2025 考研英语一 错题集",
  "big": "2025",
  "exam": "考研英语（一）",
  "paper": "2025 年全国硕士研究生招生考试",
  "sections": [
    {"id": "reading", "title": "阅读理解", "short": "阅读", "desc": "共 {n} 题。", "range": [21, 40], "optcols": "cols-1"}
  ],
  "questions": [
    {"no": 21, "section": "reading", "type": "细节题", "topic": "阅读理解 · 细节",
     "stem": ["第一段……"], "ask": "…?", "options": ["…", "…", "…", "…"]}
  ]
}
```

## 管综精修版（legacy）

`legacy/guanzong/` 保留了针对 199 管综五年数据（133 题）精修的脚本与原始数据，可复现 9 份成品——除单年错题集外，还有按题型分组乱序的合订做题版、逐题详解答案册，以及双面打印装订的黑白成册版：

```bash
python legacy/guanzong/year_2025.py            # 单年错题集（精修版）
python legacy/guanzong/workbook.py             # 合订做题版：分组 → 乱序 → 两遍渲染
python legacy/guanzong/finalize_workbook.py    # 合订版书签与元数据
python legacy/guanzong/workbook_bw.py          # 做题版 · 黑白打印成册版（4 的倍数页 / 镜像装订边距 / 页脚）
python legacy/guanzong/answer_key.py           # 答案册（详解 + 通法 + 81 张 SVG 图）
python legacy/guanzong/answer_key_bw.py        # 答案册 · 黑白打印成册版
python legacy/guanzong/import_to_papers.py     # 旧数据 → papers/guanzong-*.json
```

说明：通用引擎 `tools/book.py` 目前覆盖「单卷错题集」；合订做题版、答案册的通用化仍在进行，暂时以管综精修版保留。

## 技术栈

- **AI**：多模态模型（按 `prompts/` 提示词完成识别、抄录、归类与解析撰写）
- **排版**：手写 HTML + CSS，Playwright（Chromium）打印 A4 PDF
- **后处理**：PyMuPDF（书签、元数据、页脚、镜像装订边距、补白页）、pypdfium2（取页码）、fontTools（页脚字体子集化）
- **数据**：JSON，无数据库

## 声明

- 真题原文版权归原命题机构所有。本仓库的题目与解析仅用于个人学习、复习整理，**不得用于商业用途**；如有侵权请联系删除。
- 原始错题照片与手写批改痕迹属于个人隐私，不随仓库发布（`photos/` 已在 `.gitignore` 中）。
- 代码以 [MIT](LICENSE) 许可开源；题目内容与解析仅供学习交流。
