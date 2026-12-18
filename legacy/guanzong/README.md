# Guanzong preset (legacy, Chinese only)

Refined scripts and raw data for the **199 Management Joint Exam (China)** — five years (2017 / 2020 / 2023 / 2024 / 2025, 133 questions).

The generic engine `tools/book.py` handles any paper JSON; this folder keeps the Chinese-only advanced builders for the guanzong dataset:

| Script | Output |
|---|---|
| `year_2017.py` … `year_2025.py` | Single-year mistake book (year-specific cover text, overview map, index) |
| `workbook.py` + `finalize_workbook.py` | Combined workbook: grouped into 9 question types, shuffled with a fixed seed, renumbered 01–133, two-pass page fill, bookmarks |
| `workbook_bw.py` | Combined workbook, B&W print edition (grayscale, mirrored binding margins, page count padded to a multiple of 4, footer page number + running title) |
| `answer_key.py` | Answer key (133 questions: key point + analysis + general method, 81 inline SVG figures) |
| `answer_key_bw.py` | Answer key, B&W print edition |
| `import_to_papers.py` | Convert legacy data into generic paper JSON (`papers/guanzong-*.json`) |

## Data

- `questions/2017.py … 2025.py`: questions (`MATH_A` / `MATH_B` / `LOGIC` / `GROUPS`)
- `answers/p01.json … p06.json`: explanations keyed by combined number 1–133
- `answers/expected.json`: answer key table
- `items.json`: combined-workbook index (number ↔ year · original no. · type · topic)
- `load.py`: loader for `questions/*.py`

## Run

```bash
python legacy/guanzong/year_2025.py
python legacy/guanzong/workbook.py && python legacy/guanzong/finalize_workbook.py
python legacy/guanzong/workbook_bw.py
python legacy/guanzong/answer_key.py
python legacy/guanzong/answer_key_bw.py
```

Outputs go to `dist/` at the repository root; intermediate files go to `build/`. Paths and fonts come from `tools/paths.py` (`GZ_FONT_DIR` / `GZ_CHROMIUM` apply here too).
