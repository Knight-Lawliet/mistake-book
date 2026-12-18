# 管综错题集 · AI 错题整理与自动排版

> 把自己的错题照片交给 AI，自动整理成一本可打印、可重做的错题集。

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Playwright](https://img.shields.io/badge/Playwright-Chromium-2EAD33?logo=playwright&logoColor=white)](https://playwright.dev/python/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## 这是什么

一套面向 **199 管理类联考综合能力（管综）** 的错题整理工具链：

1. **上传错题照片**：真题卷、练习册上批改过的错题，拍下来即可；
2. **AI 提取与归类**：按 [`prompts/`](prompts/) 里的提示词，AI 判断哪些是错题，逐题抄录题干、条件、选项、表格与图形，标注题型考点，输出结构化数据；
3. **AI 写解析**：同一批题再交给 AI，逐题生成「答案 + 解析 + 题型通法 + 示意图」；
4. **自动排版出书**：`tools/` 把数据渲染成 A4 PDF——单年错题集、按题型归并乱序的合订做题版、答案册、以及双面打印装订的黑白版。

仓库内置了 **2017 / 2020 / 2023 / 2024 / 2025 五年 133 道错题** 的完整数据与成品，作为这条流程跑通后的样例。

## 成品预览

| 单年错题集（留白重做） | 合订做题版（按题型分组） |
|---|---|
| ![单年错题集封面](docs/preview/year-cover.png) | ![合订做题版内页](docs/preview/workbook-page.png) |

| 答案册（逐题详解 + 通法） | 黑白打印成册版（双面装订） |
|---|---|
| ![答案册内页](docs/preview/answer-key-page.png) | ![黑白版内页](docs/preview/bw-page.png) |

## 四种成品

| 成品 | 内容 | 适合 |
|---|---|---|
| `{年份}管综错题集.pdf` | 单年错题：封面 / 目录 / 错题地图 / 错题索引 / 题卡（含重做栏与错因勾选），**不含答案** | 每套卷子整理成一本，隔周重做 |
| `管综错题集·做题版（五卷合订）.pdf` | 五年错题按 9 个题型分组、组内固定种子乱序、全册连续编号；题卡只有「题号 + A–E 答案涂点 + 题干选项 + 解题区」 | 二轮刷题，按题型集中突破 |
| `…·答案册.pdf` | 133 题逐题「答案要点 + 第一部分解析 + 第二部分通法」，含 81 张 SVG 示意图，前附两栏速查答案表 | 对答案、补通法 |
| `…·黑白打印成册版.pdf` / `…·答案册·黑白打印成册版.pdf` | 纯灰阶、镜像页边距（内 22 mm / 外 14 mm）、页数为 4 的倍数、页脚外侧页码 + 内侧书名、PDF 书签 | 双面打印、骑马钉 / 胶装 |

## 工作流

```mermaid
flowchart LR
  A[错题照片] --> B["AI 提取<br/>prompts/01-extract-questions.md"]
  B --> C["data/questions/&lt;年份&gt;.json"]
  C --> D["AI 写解析<br/>prompts/02-write-answers.md"]
  D --> E["data/answers/pXX.json"]
  C --> F["排版引擎 tools/"]
  E --> F
  F --> G["dist/ 下的 PDF"]
```

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt
playwright install chromium

# 2. 字体（任选其一：装进系统字体目录，或用 GZ_FONT_DIR 指向字体所在目录）
#    需要 Noto Serif SC、Noto Sans SC（可变字体 TTF）与 Source Han Sans CN（页脚用）

# 3. 生成（以 2025 单年册为例）
python tools/year_2025.py          # -> dist/2025管综错题集.pdf
python tools/workbook.py           # -> dist/管综错题集·做题版（五卷合订）.pdf
python tools/finalize_workbook.py  #   加书签与元数据
python tools/workbook_bw.py        # -> …·黑白打印成册版.pdf
python tools/answer_key.py         # -> …·答案册.pdf
python tools/answer_key_bw.py      # -> …·答案册·黑白打印成册版.pdf
python tools/check.py              # 数据自检：题量 / 答案覆盖 / 答案一致性
```

也可以直接用 `make`：`make year YEAR=2025`、`make workbook`、`make key-bw`、`make all`、`make check`。

可选环境变量：

| 变量 | 作用 |
|---|---|
| `GZ_FONT_DIR` | 字体目录（默认 `C:/Windows/Fonts`） |
| `GZ_CHROMIUM` | 指定本机已有的 Chromium 可执行文件（默认用 `playwright install` 的浏览器） |
| `KEY_OUT` | 覆盖答案册输出路径 |

## 用 AI 整理自己的错题

1. 把错题拍照，按题号顺序整理好（照片只留在本地，`photos/` 已加入 `.gitignore`）。
2. 打开任意支持图片的多模态 AI，使用 [`prompts/01-extract-questions.md`](prompts/01-extract-questions.md) 的提示词，上传照片，得到题目 JSON，保存为 `data/questions/2026.json`。
3. 再用 [`prompts/02-write-answers.md`](prompts/02-write-answers.md) 让 AI 逐题写答案解析，保存为 `data/answers/p01.json` 等（可选）。
4. 生成单年错题集：

   ```bash
   python tools/book.py --year 2026
   # 或指定任意数据文件与输出路径
   python tools/book.py --data data/questions/2026.json --out dist/我的错题集.pdf
   ```

`tools/book.py` 是通用生成器：自动统计题量、生成封面 / 目录 / 错题地图 / 索引 / 题卡，支持数学两类题型、逻辑九类题型与共用题干题组。

## 仓库结构

```text
.
├─ prompts/                 AI 提示词：提取错题、写答案解析
├─ data/
│  ├─ questions/            题目数据（2017–2025 为 Python 模块，新数据可用 JSON）
│  ├─ answers/              答案解析 p01–p06.json、标准答案表 expected.json
│  └─ index/items.json      合订版索引（全册编号 ↔ 年份·原题号·题型·考点）
├─ tools/
│  ├─ paths.py              路径与字体配置（可用环境变量覆盖）
│  ├─ load.py               统一读取题目数据
│  ├─ book.py               通用单年错题集生成器（读 JSON / Python，任意年份）
│  ├─ year_2017.py … year_2025.py   内置五年的精修版单年册（含逐年文案）
│  ├─ workbook.py           合订做题版：分组 → 乱序 → 编号 → 两遍渲染回填目录
│  ├─ finalize_workbook.py  合订做题版书签与元数据
│  ├─ workbook_bw.py        做题版 · 黑白打印成册版
│  ├─ answer_key.py         答案册（详解 + 通法 + 配图）
│  ├─ answer_key_bw.py      答案册 · 黑白打印成册版
│  └─ check.py              数据自检
├─ docs/                    数据格式说明、预览图
├─ build/                   中间产物（HTML、预览、pass1 PDF，不入库）
├─ dist/                    成品 PDF（不入库，可自行构建或发布到 Releases）
└─ photos/                  原始错题照片（不入库）
```

## 内置数据

| 年份 | 错题数 | 数学 | 逻辑 | 页数 |
|---|---|---|---|---|
| 2017 | 29 | 12 | 17（含 1 个题组） | 16 |
| 2020 | 19 | 12 | 7 | 12 |
| 2023 | 28 | 15 | 13 | 16 |
| 2024 | 22 | 8 | 14（含 1 个题组） | 14 |
| 2025 | 35 | 15 | 20（含 4 个题组） | 18 |
| **合计** | **133** | **62** | **71** | 合订 68 / 答案册 134 |

数据格式、字段说明见 [`docs/data-format.md`](docs/data-format.md)。

## 技术栈

- **AI**：多模态模型（按 `prompts/` 提示词完成识别、抄录、归类与解析撰写）
- **排版**：手写 HTML + CSS，Playwright（Chromium）打印 A4 PDF；两遍渲染用隐藏标记回填目录页码
- **后处理**：PyMuPDF（书签、元数据、页脚、镜像装订边距、补白到 4 的倍数页）、pypdfium2（取页码）、fontTools（页脚字体子集化）
- **数据**：JSON / Python 模块，无数据库

## 声明

- 真题原文版权归原命题机构所有。本仓库的题目与解析仅用于个人学习、复习整理，**不得用于商业用途**；如有侵权请联系删除。
- 原始错题照片与手写批改痕迹属于个人隐私，不随仓库发布（`photos/` 已在 `.gitignore` 中）。
- 代码以 [MIT](LICENSE) 许可开源；题目内容与解析仅供学习交流。
