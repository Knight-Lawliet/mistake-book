# 管综精修版（legacy）

这里是 **199 管理类联考综合能力（管综）** 的五年（2017 / 2020 / 2023 / 2024 / 2025，133 题）精修版脚本与数据。

通用引擎 `tools/book.py` 已能处理任意试卷 JSON；这个目录保留了管综专用的进阶成品生成器：

| 脚本 | 产出 |
|---|---|
| `year_2017.py` … `year_2025.py` | 单年错题集（逐年封面文案、错题地图、索引） |
| `workbook.py` + `finalize_workbook.py` | 五卷合订做题版：按 9 个题型分组、组内固定种子乱序、全册连续编号、两遍渲染回填目录页码、书签 |
| `workbook_bw.py` | 做题版 · 黑白打印成册版（纯灰阶、镜像装订边距、页数补到 4 的倍数、页脚页码 + 书名） |
| `answer_key.py` | 答案册（133 题逐题：答案要点 + 解析 + 通法，81 张内联 SVG 图） |
| `answer_key_bw.py` | 答案册 · 黑白打印成册版 |
| `import_to_papers.py` | 把旧数据转换为通用试卷 JSON（`papers/guanzong-*.json`） |

## 数据

- `questions/2017.py … 2025.py`：题目（`MATH_A` / `MATH_B` / `LOGIC` / `GROUPS`）
- `answers/p01.json … p06.json`：答案解析（按全册题号 1–133）
- `answers/expected.json`：标准答案对照表
- `items.json`：合订版索引（全册编号 ↔ 年份·原题号·题型·考点）
- `load.py`：读取 `questions/*.py` 的统一加载器

## 运行

```bash
python legacy/guanzong/year_2025.py
python legacy/guanzong/workbook.py && python legacy/guanzong/finalize_workbook.py
python legacy/guanzong/workbook_bw.py
python legacy/guanzong/answer_key.py
python legacy/guanzong/answer_key_bw.py
```

输出统一写到仓库根目录的 `dist/`，中间产物在 `build/`。依赖 `tools/paths.py` 的路径与字体配置（`GZ_FONT_DIR` / `GZ_CHROMIUM` 同样适用）。
