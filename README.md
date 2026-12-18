# Mistake Book · AI mistake collection & print-ready PDF generator

> Turn photos of your wrong answers into a printable, redo-friendly mistake book with AI — **for any exam, any subject**. Bilingual: English and Chinese.

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Playwright](https://img.shields.io/badge/Playwright-Chromium-2EAD33?logo=playwright&logoColor=white)](https://playwright.dev/python/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## What is this

A subject-agnostic toolchain that turns **wrong-answer photos** into a **print-ready A4 mistake book**. It works for postgraduate entrance exams, CET-4/6, bar exams, CPA, finals, contests — anything with a written paper.

1. **Upload photos** of graded papers, workbooks, or your mistake notebook.
2. **AI extracts structured data**: using [`prompts/01-extract-questions.md`](prompts/01-extract-questions.md), a multimodal AI decides which questions were wrong, transcribes stems / materials / options / tables / figures, splits the paper into its real sections, tags each question with type and topic, and outputs one **paper JSON**.
3. **AI writes the explanations (optional)**: [`prompts/02-write-answers.md`](prompts/02-write-answers.md) produces answer + key point + full analysis + general method + optional SVG figure for every question, stored in each question's `answer` field.
4. **One-command layout**: `tools/book.py` renders the JSON into an A4 PDF — cover, contents, overview map, index, and question cards with room to redo. **No answers inside.**

Built-in examples: five years of China's 199 Management Joint Exam (2017–2025, 133 questions) in `papers/guanzong-*.json`, plus a non-Chinese-subject demo in `papers/demo-english.json`. `legacy/guanzong/` keeps the refined Chinese-only builders (combined workbook, answer key, black-and-white print edition).

## Preview

| Cover (generated from any paper) | Question cards: multiple choice / conditions / shared-material set |
|---|---|
| ![Cover](docs/preview/year-cover.png) | ![Cards](docs/preview/workbook-page.png) |

| Answer key (explanations + methods, legacy preset) | Black-and-white print edition (legacy preset) |
|---|---|
| ![Answer key](docs/preview/answer-key-page.png) | ![B&W](docs/preview/bw-page.png) |

## Workflow

```mermaid
flowchart LR
  A["Wrong-answer photos<br/>(any exam, any subject)"] --> B["AI extraction<br/>prompts/01-extract-questions.md"]
  B --> C["papers/&lt;name&gt;.json"]
  C --> D["AI explanations (optional)<br/>prompts/02-write-answers.md"]
  C --> E["Layout<br/>tools/book.py"]
  D --> E
  E --> F["dist/&lt;title&gt;.pdf"]
```

## What it can typeset

`tools/book.py` only looks at fields, so it is not tied to any subject:

| Content shape | How to write it | Result |
|---|---|---|
| Single-choice question | `options` (2–8 items) + `optcols` | Auto A/B/C… labels, 1–5 columns |
| Multi-select / true-false | same as above | same |
| Condition / sub-item question | `conds` | Rendered as a （1）（2）… block |
| Material + question | `stem` (array of paragraphs) + `ask` | Paragraphs, bold question line |
| Shared-material set | `shared` + `subs` | One group card, each sub-question with its own redo block |
| Fill-in / short answer / essay | no `options` | No options or bubbles, redo block only |
| Table / figure | `extra` (HTML table) / `fig` (inline SVG) | Tables and diagrams inside the card |
| Section-level note | `section.rule` | Box at the start of the section (e.g. A–E definitions) |

Every card ends with a **Redo answer / Date / Time / Cause (Concept · Method · Calc · Careless · Speed · Guess) / Correction** block — or pass `--no-redo` to omit it.

## Quick start

```bash
# 1. Install dependencies
pip install -r requirements.txt
playwright install chromium

# 2. Fonts (install into the system font folder, or point GZ_FONT_DIR to a folder)
#    Needs Noto Serif SC, Noto Sans SC (variable TTF) and Source Han Sans CN (for the footer)

# 3. Generate (built-in 2025 example)
python tools/book.py --paper guanzong-2025     # -> dist/2025管综错题集.pdf
python tools/check.py                          # validate every paper JSON in papers/

# English demo paper
python tools/book.py --paper demo-english      # -> dist/2025 English I Mistake Book (demo).pdf
```

Or `make book PAPER=guanzong-2025`, `make check`.

Environment variables:

| Variable | Purpose |
|---|---|
| `GZ_FONT_DIR` | Font folder (default `C:/Windows/Fonts`) |
| `GZ_CHROMIUM` | Path to an existing Chromium executable (default: the browser installed by `playwright install`) |

## Build your own mistake book (any subject)

1. **Take photos** of your wrong questions in question-number order (photos stay local; `photos/` is in `.gitignore`).
2. **Extract**: open any multimodal AI, paste the prompt from [`prompts/01-extract-questions.md`](prompts/01-extract-questions.md) (Chinese version: [`prompts/zh/01-extract-questions.md`](prompts/zh/01-extract-questions.md)), upload the photos, tell it the exam / subject, and save the returned JSON as `papers/my-paper.json`.
3. **Explain (optional)**: use [`prompts/02-write-answers.md`](prompts/02-write-answers.md) to fill each question's `answer` field.
4. **Validate**: `python tools/check.py papers/my-paper.json`.
5. **Build**: `python tools/book.py --paper my-paper` → `dist/<title>.pdf`. Print and redo.

## Repository layout

```text
.
├─ prompts/                    AI prompts: extract questions, write explanations
│  └─ zh/                      Chinese versions of both prompts
├─ papers/                     Paper JSON (examples: guanzong-2017 … 2025, demo-english)
├─ tools/
│  ├─ book.py                  Generic generator: any paper JSON -> A4 mistake book PDF
│  ├─ check.py                 Paper JSON validator
│  └─ paths.py                 Paths & fonts (overridable via environment variables)
├─ docs/
│  ├─ paper-format.md          Paper JSON schema
│  └─ preview/                 Preview images for this README
├─ legacy/guanzong/            Refined Chinese-only preset (see below)
├─ build/                      Intermediate files (HTML, pass-1 PDF; not tracked)
├─ dist/                       Output PDFs (not tracked)
└─ photos/                     Raw photos (not tracked)
```

## Paper JSON format

One paper = one JSON file. Full schema and examples: [`docs/paper-format.md`](docs/paper-format.md). Minimal shape:

```json
{
  "title": "2025 English I Mistake Book",
  "big": "2025",
  "exam": "Postgraduate Entrance Exam · English I",
  "paper": "2025 National Entrance Examination",
  "lang": "en",
  "sections": [
    {"id": "reading", "title": "Reading Comprehension", "short": "Reading",
     "desc": "Collected: {n} questions.", "range": [21, 40], "optcols": "cols-1"}
  ],
  "questions": [
    {"no": 21, "section": "reading", "type": "Detail question", "topic": "Reading · Detail",
     "stem": ["Passage paragraph…"], "ask": "…?", "options": ["…", "…", "…", "…"]}
  ]
}
```

## Bilingual support

- **PDF chrome**: English by default. Set `"lang": "zh"` in a paper JSON to render Chinese labels (封面、目录、错题地图、重做栏 etc.). The built-in guanzong papers set `"lang": "zh"`; `demo-english.json` uses the default English UI.
- **Prompts**: English in `prompts/`, Chinese in `prompts/zh/`.
- **README / docs**: English.

## Legacy guanzong preset (Chinese only)

`legacy/guanzong/` keeps the refined builders and raw data for the 199 Management Joint Exam (five years, 133 questions). Besides the single-year book, they produce a combined workbook grouped by question type, a full answer key, and black-and-white print editions:

```bash
python legacy/guanzong/year_2025.py            # single-year mistake book (refined)
python legacy/guanzong/workbook.py             # combined workbook: group -> shuffle -> two-pass render
python legacy/guanzong/finalize_workbook.py    # bookmarks & metadata
python legacy/guanzong/workbook_bw.py          # workbook, B&W print edition (multiples of 4 pages, mirrored margins, footers)
python legacy/guanzong/answer_key.py           # answer key (analysis + methods + 81 SVG figures)
python legacy/guanzong/answer_key_bw.py        # answer key, B&W print edition
python legacy/guanzong/import_to_papers.py     # legacy data -> papers/guanzong-*.json
```

Note: the generic engine `tools/book.py` currently covers the single-paper mistake book; the combined workbook and answer key are still Chinese-only presets. Generic versions are the next step.

## Tech stack

- **AI**: multimodal models (recognition, transcription, tagging and explanations follow the prompts in `prompts/`)
- **Layout**: hand-written HTML + CSS, printed to A4 PDF by Playwright (Chromium)
- **Post-processing**: PyMuPDF (bookmarks, metadata, footers, mirrored binding margins, padding pages), pypdfium2 (page lookup), fontTools (footer font subsetting)
- **Data**: JSON, no database

## License & disclaimer

- Past exam texts remain the property of their original exam boards. The questions and explanations in this repository are for personal study only and **must not be used commercially**; contact the owner for removal if anything infringes.
- Raw photos and handwritten marks are private and are not published (`photos/` is ignored).
- Code is released under the [MIT](LICENSE) license; question content and explanations are for study and discussion only.
