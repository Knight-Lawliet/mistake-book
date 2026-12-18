# Paper JSON format

One paper = one JSON file (put it in `papers/`, or pass any path with `--data`).
`tools/book.py` only depends on the fields below — **no subject, exam type or question type is hard-coded**.

```json
{
  "id": "guanzong-2025",
  "lang": "zh",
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

## 1. Top-level fields (all optional except `sections` / `questions`)

| Field | Meaning | Default |
|---|---|---|
| `id` | Paper identifier | file name |
| `lang` | UI language: `"en"` (default) or `"zh"` | `"en"` |
| `title` | Book title (HTML title, default PDF file name) | `{big} Mistake Book` (en) / `{big} 错题集` (zh) |
| `big` | Huge cover text (year / short subject name, ≤8 chars recommended) | same as `year` |
| `exam` | Cover top-left (exam / subject) | `Exam mistake collection` / `试卷错题整理` |
| `paper` | Cover top-right (paper source) | empty |
| `paper_label` | Prefix for the overview lead sentence, e.g. `2025 English I` | `{big}` |
| `subtitle` | Cover subtitle | same as `exam` |
| `tagline` | Small cover slogan | localized default |
| `date` | Cover date | empty |
| `footer` | Left footer text | same as `title` |
| `pool` | Total questions in the original paper (overview lead only) | hidden |

## 2. `sections`: parts of the paper

```json
{
  "id": "reading-a",
  "title": "Reading Comprehension (Part A)",
  "short": "Reading A",
  "en": "READING COMPREHENSION",
  "desc": "Collected: {n} questions, 2 points each. Locate the sentence first, then compare options.",
  "range": [21, 40],
  "cells_per_row": 15,
  "optcols": "cols-1",
  "rule": {
    "title": "Unified options (optional)",
    "items": [["A", "Statement for option A"], ["B", "Statement for option B"]]
  }
}
```

| Field | Meaning |
|---|---|
| `id` | Unique id; questions reference it via `section` |
| `title` | Section title (contents, section header, stats) |
| `short` | Short name used in the index "Section" column (defaults to `title`) |
| `en` | Small English kicker in the section header (may be empty) |
| `desc` | Section intro; `{n}` is replaced with the number of collected questions |
| `range` | Question-number range `[from, to]` for the overview map; omit to use min–max of collected numbers |
| `cells_per_row` | Max number cells per map row (default 15) |
| `optcols` | Default option columns for this section: `cols-1` / `cols-2` / `cols-3` / `cols-4` / `cols-5` |
| `rule` | Optional box before the section (e.g. A–E definitions, scoring notes) |

## 3. `questions`: the items

A question is either a **single question** or a **shared-material set** (with `subs`).

### Common fields

| Field | Meaning |
|---|---|
| `no` | Question number: integer (`3`) or string (`"54 / 55"`, `"I.1"`). Integers are zero-padded when rendered |
| `section` | Section `id` (defaults to the first section) |
| `type` | Question type / label, e.g. `Detail question`, `Strengthen`; shown as the first tag on the card |
| `topic` | Topic tag, e.g. `Solid geometry · Sphere & cylinder`; shown only when different from `type` |
| `stem` | Stem: string, or array of strings (one per paragraph) |
| `ask` | Question sentence (typeset separately from the stem) |
| `options` | Array of option texts (**without** `A.` prefixes — letters are added automatically, max 8) |
| `conds` | Condition / sub-item list rendered as a （1）（2）… block |
| `optcols` | Overrides the section's option columns |
| `fig` / `figw` | Inline SVG figure / figure width (e.g. `"40mm"`) |
| `extra` / `extra_pos` | Extra HTML (e.g. `<table class="tbl">…</table>`), placed before the stem with `"before"`, after it by default |
| `note` | Remark (missing text in photo, original margin note…), rendered as a `Note · …` tag |
| `answer` | Optional answer object (see section 5); `book.py` ignores it, answer-key tools use it |

### Content shapes

| Shape | How to write it |
|---|---|
| Single choice | `options` (2–8) + `optcols` |
| Condition / sub-item | `conds: ["…", "…"]` |
| Material + question | `stem` (array of paragraphs) + `ask` |
| Fill-in / short answer / essay | no `options`; just `stem` (and optional `ask`) → no options, no bubbles, redo block only |
| Shared-material set | `shared` (array of paragraphs) + `subs` (array of sub-questions) |

### Shared-material set example

```json
{
  "no": "54 / 55",
  "section": "logic",
  "type": "Analytical reasoning",
  "topic": "Analytical reasoning · Scheduling",
  "shared": ["A cinema schedules five films…", "(1) A is before B; (2) C is after D."],
  "subs": [
    {"no": 54, "ask": "Which of the following can be concluded?",
     "options": ["…", "…", "…", "…", "…"], "optcols": "cols-3"},
    {"no": 55, "ask": "Which of the following is impossible?",
     "options": ["…", "…", "…", "…", "…"], "optcols": "cols-1"}
  ]
}
```

Sub-questions also accept `stem`, `conds`, `options`, `optcols`, `answer`.

## 4. `stats`: overview stat cards

```json
"stats": [
  {"name": "Math", "sections": ["math-a", "math-b"]},
  {"name": "Logic", "sections": ["logic"]}
]
```

- If omitted, one card per section is generated.
- Each card shows the group total and a split by section; when a group has more distinct `type`s than sections, it switches to a type-distribution bar chart.
- The cover stats also come from here (first 3 groups + total).

## 5. `answer`: explanations (optional)

Attached to a question (or sub-question), used by answer-key tools and validation:

```json
"answer": {
  "ans": "E",
  "why": "5r/6, i.e. r − r/6 (only the lower hemisphere displaces water)",
  "analysis": "<p>…</p><ul class=\"steps\"><li>…</li></ul><div class=\"tip\"><b>Common trap:</b>…</div>",
  "method": "Signal: …\nSteps: …\nTraps: …",
  "fig": "<svg class=\"svg-fig\" viewBox=\"0 0 260 170\" …>…</svg>"
}
```

- For multiple choice, `ans` is a single uppercase letter; for fill-in / subjective questions write the answer or key points.
- `analysis` should only use simple HTML: `p / b / i / br / ul / ol / li / div.tip / sub / sup / span`.
- `fig` is optional; math subscripts can be written as `a_n`, `a_{n+2}` (converted to `<sub>` by answer-key builders).

## 6. Validation

```bash
python tools/check.py                  # validate every paper in papers/
python tools/check.py papers/x.json    # validate one file
```

Checks: valid JSON, valid `sections` / `section` references, unique question numbers, 2–8 options, choice answers within the option range, valid `stats` references.

## 7. Build commands

```bash
python tools/book.py --paper guanzong-2025          # reads papers/guanzong-2025.json
python tools/book.py --data my/paper.json           # any path
python tools/book.py --paper my-paper --no-redo     # omit the redo / correction block
python tools/book.py --paper my-paper --out dist/xxx.pdf --title "Custom title"
```
