# 试卷 JSON 格式

一份试卷 = 一个 JSON 文件（放在 `papers/` 下，或任意路径用 `--data` 指定）。
生成器 `tools/book.py` 只依赖下面这些字段，**与科目、题型无关**——任何考试都可以用同一套结构描述。

```json
{
  "id": "guanzong-2025",
  "title": "2025管综错题集",
  "big": "2025",
  "exam": "199 管理类联考 · 综合能力",
  "paper": "2025 年全国硕士研究生招生考试",
  "paper_label": "2025 年管综",
  "subtitle": "管理类联考综合能力 · 真题错题整理",
  "tagline": "只收错题 · 不附答案 · 留白重做",
  "date": "2026.12.18",
  "footer": "2025 管综 · 错题集",
  "pool": 57,
  "sections": [ … ],
  "stats": [ … ],
  "questions": [ … ]
}
```

## 1. 顶层字段（全部可选，除 `sections` / `questions`）

| 字段 | 作用 | 默认 |
|---|---|---|
| `id` | 试卷标识 | 文件名 |
| `title` | 书名（HTML 标题、默认 PDF 文件名） | `{big} 错题集` |
| `big` | 封面超大字号文字（年份 / 科目简称，建议 ≤8 字） | 同 `year` |
| `exam` | 封面左上角（考试 / 科目） | `试卷错题整理` |
| `paper` | 封面右上角（试卷来源） | 空 |
| `paper_label` | 错题地图首句前缀，如「2025 年管综」 | `{big} 年` |
| `subtitle` | 封面副标题 | 同 `exam` |
| `tagline` | 封面小字口号 | `只收错题 · 不附答案 · 留白重做` |
| `date` | 封面日期 | 空 |
| `footer` | 页脚左侧文字 | 同 `title` |
| `pool` | 原卷总题量（只用于错题地图说明文字） | 不显示 |

## 2. `sections`：题型 / 部分

```json
{
  "id": "reading-a",
  "title": "阅读理解 A 节",
  "short": "阅读 A",
  "en": "READING COMPREHENSION",
  "desc": "共 {n} 题，每题 2 分。先看题干定位原文，再比对选项。",
  "range": [21, 40],
  "cells_per_row": 15,
  "optcols": "cols-1",
  "rule": {
    "title": "统一选项说明（可选）",
    "items": [["A", "说明文字"], ["B", "说明文字"]]
  }
}
```

| 字段 | 说明 |
|---|---|
| `id` | 唯一标识，题目的 `section` 引用它 |
| `title` | 板块标题（目录、页头、统计） |
| `short` | 索引表「模块」列用的短名（默认同 `title`） |
| `en` | 页头英文小字（可空） |
| `desc` | 板块导语，`{n}` 会替换成该板块错题数 |
| `range` | 错题地图题号范围 `[起, 止]`；不写则取该板块错题的最小～最大题号 |
| `cells_per_row` | 错题地图每行最多放几个题号（默认 15） |
| `optcols` | 该板块默认选项列数：`cols-1` / `cols-2` / `cols-3` / `cols-4` / `cols-5` |
| `rule` | 可选：板块前的统一说明框（如条件充分性判断的 A–E 定义、多选题评分说明） |

## 3. `questions`：题目

一道题可以是**单题**，也可以是**共用材料题组**（带 `subs`）。

### 通用字段

| 字段 | 说明 |
|---|---|
| `no` | 题号：数字（`3`）或字符串（`"54 / 55"`、`"一、1"`）。数字会在排版时补零显示 |
| `section` | 所属板块 `id`（省略则归入第一个板块） |
| `type` | 题型 / 细分标签，如 `加强支持`、`阅读理解 · 细节题`；会显示为题卡上的第一个标签 |
| `topic` | 考点标签，如 `立体几何 · 球与圆柱体积`；与 `type` 不同时才显示 |
| `stem` | 题干：字符串，或字符串数组（一段一个元素） |
| `ask` | 提问句（与 `stem` 分开排版） |
| `options` | 选项文本数组（**不带** `A.` 前缀，排版自动加 A/B/C…，最多 8 个） |
| `conds` | 条件 / 分项列表，渲染成（1）（2）… 的条件块（如条件充分性判断、多条件分析题） |
| `optcols` | 覆盖板块的选项列数 |
| `fig` / `figw` | 内联 SVG 图 / 图宽（如 `"40mm"`） |
| `extra` / `extra_pos` | 额外 HTML 片段（如 `<table class="tbl">…</table>`），`before` 插在题干前，默认题干后 |
| `note` | 备注（照片缺字、原卷批注等），显示为「原批注 · …」标签 |
| `answer` | 可选：答案解析对象，见第 5 节（`book.py` 不使用，供答案册使用） |

### 形态对照

| 形态 | 写法 |
|---|---|
| 单项选择题 | `options`（2–8 个）+ `optcols` |
| 条件 / 分项题 | `conds: ["…", "…"]` |
| 材料 + 提问 | `stem`（多段数组）+ `ask` |
| 填空 / 简答 / 论述 | 不写 `options`，只写 `stem`（可加 `ask`）→ 无选项、无涂点，只留重做栏 |
| 共用材料题组 | `shared`（材料段落数组）+ `subs`（小题数组） |

### 题组示例

```json
{
  "no": "54 / 55",
  "section": "logic",
  "type": "分析推理",
  "topic": "分析推理 · 排片",
  "shared": ["某影院一天要排 5 部影片……", "（1）甲在乙之前；（2）丙在丁之后。"],
  "subs": [
    {"no": 54, "ask": "根据以上信息，可以得出以下哪项？",
     "options": ["…", "…", "…", "…", "…"], "optcols": "cols-3"},
    {"no": 55, "ask": "以下哪项不可能是放映顺序？",
     "options": ["…", "…", "…", "…", "…"], "optcols": "cols-1"}
  ]
}
```

`subs` 里的小题还支持 `stem`、`conds`、`options`、`optcols`、`answer`。

## 4. `stats`：错题地图的统计卡

```json
"stats": [
  {"name": "数学", "sections": ["math-a", "math-b"]},
  {"name": "逻辑", "sections": ["logic"]}
]
```

- 不写时按每个 `section` 各生成一张卡。
- 每张卡显示：分组总数、各板块数量；当组内出现的 `type` 种类多于板块数时，自动改画题型分布条形图。
- 封面统计数字也取自这里（最多显示前 3 组 + 合计）。

## 5. `answer`：答案解析（可选）

挂在小题或单题上，供后续答案册 / 自检使用：

```json
"answer": {
  "ans": "E",
  "why": "5r/6，即 r − r/6（只排开下半球）",
  "analysis": "<p>…</p><ul class=\"steps\"><li>…</li></ul><div class=\"tip\"><b>易错：</b>…</div>",
  "method": "识别信号：…\n步骤：…\n易错：…",
  "fig": "<svg class=\"svg-fig\" viewBox=\"0 0 260 170\" …>…</svg>"
}
```

- 选择题的 `ans` 为一个大写字母；填空 / 主观题写答案要点。
- `analysis` 只使用简单 HTML：`p / b / i / br / ul / ol / li / div.tip / sub / sup / span`。
- `fig` 可选；数学下标可写 `a_n`、`a_{n+2}`（答案册排版时自动转 `<sub>`）。

## 6. 自检

```bash
python tools/check.py                  # 校验 papers/ 下全部试卷
python tools/check.py papers/x.json    # 校验单个文件
```

检查项：JSON 可解析、`sections` / `section` 引用有效、题号不重复、选项数 2–8、选择题答案字母在选项范围内、`stats` 引用有效。

## 7. 排版命令

```bash
python tools/book.py --paper guanzong-2025     # 读 papers/guanzong-2025.json
python tools/book.py --data my/paper.json      # 任意路径
python tools/book.py --paper my-paper --no-redo   # 不排每题的重做 / 订正栏
python tools/book.py --paper my-paper --out dist/xxx.pdf --title "自定义书名"
```
