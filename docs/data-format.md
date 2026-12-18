# 数据格式

仓库里的所有成品都由 `data/` 下的三类数据生成。AI 整理错题时，产出的就是这些文件。

```text
data/
├─ questions/2017.py … 2025.py   # 题目：题干、条件、选项、考点（不含答案）
├─ answers/p01.json … p06.json   # 答案解析：答案、要点、解析、通法、配图
├─ answers/expected.json         # 标准答案对照表（题号 → 字母），用于自检
└─ index/items.json              # 合订版索引：全册编号 ↔ 年份·原题号·题型·考点
```

## 1. 题目 `data/questions/<年份>`

两种写法都支持：

- **JSON**（推荐，AI 直接产出）：`data/questions/2026.json`，字段见 `prompts/01-extract-questions.md`。
- **Python 模块**（内置五年使用）：`MATH_A` / `MATH_B` / `LOGIC` / `GROUPS`（或 `GROUP_54_55`）几个列表，元素为 `dict`，字段与 JSON 完全一致。

### 字段

| 字段 | 适用 | 说明 |
|---|---|---|
| `no` | 全部 | 原题号，数字；题组写字符串如 `"54 / 55"` |
| `topic` | 全部 | 考点标签，如 `立体几何 · 球与圆柱体积` |
| `mod` | 全部 | 模块名，缺省按题型自动补（如 `数学 · 问题求解`） |
| `kind` | 逻辑 / 题组 | 逻辑题型：形式逻辑 / 加强支持 / 削弱质疑 / 解释评价 / 论证评价 / 推论题 / 综合推理 / 分析推理 |
| `stem` | 全部 | 题干。`math_a` / `math_b` 为字符串；`logic` 为字符串数组（一段一个元素）；`groups` 的共用材料放 `shared` |
| `conds` | 条件充分性判断 | 两个条件文本 `[条件（1）, 条件（2）]` |
| `ask` | 逻辑 / 题组小题 | 提问句，单独放 |
| `opts` | 选择题 | 5 个选项文本（不带 `A.` 前缀） |
| `optcols` | 选择题 | 选项列数：`cols-5` / `cols-3` / `cols-1` |
| `subs` | 题组 | 小题列表，每项含 `no` / `ask` / `opts` / `optcols` |
| `fig` / `figw` | 可选 | 内联 SVG 图与图宽（如 `40mm`） |
| `extra` / `extra_pos` | 可选 | 表格等 HTML 片段，插在题干前（`before`）或后（`after`） |
| `note` | 可选 | 补充说明（照片缺字、原卷批注等），会显示为「原批注」标签 |

### 最小示例（JSON）

```json
{
  "year": 2026,
  "title": "2026 管综错题集",
  "pool": 57,
  "math_a": [
    {"no": 2, "topic": "应用题 · 比例", "stem": "某商店……", "opts": ["A 文本", "B 文本", "C 文本", "D 文本", "E 文本"], "optcols": "cols-5"}
  ],
  "math_b": [
    {"no": 16, "topic": "代数 · 不等式", "stem": "已知 x > 0，则 x + 1/x ≥ 2。", "conds": ["x = 1", "x = 2"]}
  ],
  "logic": [
    {"no": 26, "kind": "加强支持", "topic": "加强支持 · 搭桥", "stem": ["第一段", "第二段"], "ask": "以下哪项如果为真，最能支持上述结论？", "opts": ["…", "…", "…", "…", "…"], "optcols": "cols-1"}
  ],
  "groups": [
    {"no": "54 / 55", "kind": "分析推理", "topic": "分析推理 · 排片", "shared": ["共用材料……"], "subs": [
      {"no": 54, "ask": "根据以上信息，可以得出以下哪项？", "opts": ["…", "…", "…", "…", "…"], "optcols": "cols-3"},
      {"no": 55, "ask": "以下哪项是不可能的？", "opts": ["…", "…", "…", "…", "…"], "optcols": "cols-3"}
    ]}
  ]
}
```

## 2. 答案解析 `data/answers/pXX.json`

键是题号（字符串），值：

```json
{
  "1": {
    "ans": "E",
    "why": "5r/6，即 r − r/6（只排开下半球）",
    "analysis": "<p>……</p><ul class=\"steps\"><li>……</li></ul><div class=\"tip\"><b>易错：</b>……</div>",
    "method": "识别信号：……\n步骤：……\n易错：……",
    "fig": "<svg class=\"svg-fig\" viewBox=\"0 0 260 170\" xmlns=\"http://www.w3.org/2000/svg\">…</svg>"
  }
}
```

- `analysis` 只允许简单 HTML：`p / b / i / br / ul / ol / li / div.tip / sub / sup / span`。
- `fig` 可选；有则渲染在图注「图 XX」上方。
- 数学下标可写 `a_n`、`a_{n+2}`，排版时自动转 `<sub>`。

## 3. 索引 `data/index/items.json`

合订做题版按题型重新分组、乱序、全册连续编号后，需要能回查原题，因此由 `tools/workbook.py` 生成并写出：

```json
[
  {"sec": "01", "secname": "数学 · 问题求解", "a": 1, "b": 1, "year": 2024, "orig": "13",
   "kind": "问题求解", "topic": "立体几何 · 球与圆柱体积", "mode": "mathA", "payload": {}}
]
```

- `a`、`b`：该题（或题组）在全册中的起止编号。
- `year`、`orig`：来源年份与原题号。
- `mode`：`mathA` / `mathB` / `logic` / `group`。

## 4. 自检

```bash
python tools/check.py
```

校验题目总数、各年题量、答案是否 1…N 全覆盖，以及 `pXX.json` 的 `ans` 是否与 `expected.json` 一致。
