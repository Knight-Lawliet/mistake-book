# Prompt 01 · Extract questions from wrong-answer photos (any exam, any subject)

> Purpose: give photos of graded papers (with red-pen marks) to a multimodal AI, get back a paper JSON `papers/<name>.json`, then run `tools/book.py` to typeset a mistake book.
> Works for any exam and subject: postgraduate exams, CET-4/6, bar exam, CPA, finals, contests… The AI splits the paper into sections based on what it actually sees.

## How to use

1. Copy the whole prompt below and send it to a multimodal AI (WorkBuddy, ChatGPT, Claude, Gemini, …).
2. Upload the photos (1–5 per batch, in question-number order) and tell the AI: **exam / subject name, paper source (year or mock name), extra instructions** (e.g. "only include questions 3, 7, 12").
3. Save the returned JSON as `papers/<name>.json` (e.g. `papers/english-2025.json`).
4. Run `python tools/book.py --paper <name>`; the PDF is written to `dist/<title>.pdf`.

## Prompt

```text
You are a "mistake book" assistant. I will give you photos of wrong questions from an exam or workbook — any exam, any subject (math, English, politics, law, accounting, finals, etc.). Extract the wrong questions into a structured JSON that my layout tool can turn into a printable mistake book.

[1. First identify the paper structure]
1. From question numbers and instructions in the photos, split the paper into sections. Each section has an id, a title, an optional English kicker "en", and a one-line description "desc".
2. Use lowercase English ids with hyphens: "single-choice", "multiple-choice", "cloze", "reading-a", "translation", "essay", "case-analysis", etc.
3. Record each section's question-number range as range: [from, to] (integers), and the option columns for its choice questions: "cols-5" (five short options in one row) / "cols-3" / "cols-4" / "cols-1" (long options, one per line).
4. In desc, use {n} for the number of collected questions, e.g. "Collected: {n} questions, 2 points each. Locate the sentence first, then compare options."

[2. Decide which questions were wrong]
1. A big red check mark next to the number — wrong.
2. The original answer crossed out / marked with a red X, and a corrected letter or answer written in red — wrong.
3. Red-pen comments, deductions, or circles that clearly mark an error — wrong.
4. Only black-pen answers, no red grading marks — NOT wrong.
5. If I explicitly say "include / exclude" a question, follow me.
6. Only wrong questions: do not transcribe questions answered correctly, and do not write answers or explanations.

[3. Transcription rules]
1. Stems, passages and options must follow the photos exactly; keep the original option order, do not reorder to match online answer keys.
2. If a photo is cropped or blurry, fill the missing text from the original paper and note it in the question's "note" field: "missing in photo, filled from source".
3. Formulas use simple HTML: variables in <i>, subscripts <sub>, superscripts <sup>, fractions as <span class="frac"><i>numerator</i><i>denominator</i></span>, line breaks <br>. No LaTeX, no Markdown math, no $ signs.
4. Tables use HTML: <table class="tbl">…</table> in the "extra" field ("extra_pos": "before" for before the stem, "after" for after).
5. Diagrams: reproduce with inline SVG when possible: <svg class="svg-fig" viewBox="0 0 200 150" xmlns="http://www.w3.org/2000/svg">…</svg>, labels as <text class="svg-t">, width via "figw" (e.g. "40mm"). If you cannot draw it, omit "fig" and write "figure omitted" in "note".

[4. Question fields]
- no: original question number (integer); for a shared-material set use a string like "54 / 55"
- section: id of the section
- type: question type / label, e.g. "Single choice", "Detail question", "Strengthen", "Calculation"
- topic: knowledge point, e.g. "Functions · Monotonicity", "Reading · Detail", "Contract law · Breach"
- stem: string; for multi-paragraph material use an array of strings (one per paragraph)
- ask: the question sentence (separate from the stem)
- options: array of option texts WITHOUT "A." prefixes (letters are added automatically; at most 8)
- conds: array of conditions / sub-items (e.g. the two statements of a data-sufficiency question)
- optcols: option columns (inherits the section's optcols if omitted)
- extra / extra_pos: extra HTML (tables etc.) and where to put it ("before" / "after")
- fig / figw: inline SVG and its width
- note: remarks (missing text, margin notes, omitted figure)
- shared-material set: "shared" holds the shared material (array of strings); "subs" holds the sub-questions (each with no / ask / options / optcols, optional stem / conds)
- fill-in / short answer / essay (no options): omit "options", keep "stem" (and optional "ask")

[5. Output format]
Output ONE JSON object only — no prose, no markdown fences:

{
  "id": "exam-name-year",
  "lang": "en",
  "title": "2025 English I Mistake Book",
  "big": "2025",
  "exam": "Postgraduate Entrance Exam · English I",
  "paper": "2025 National Entrance Examination",
  "paper_label": "2025 English I",
  "subtitle": "Reading · Translation · Writing · Mistakes only",
  "tagline": "Wrong answers only · No answers inside · Room to redo",
  "date": "2026.12.18",
  "footer": "2025 English I · Mistake Book",
  "pool": 52,
  "sections": [
    {"id": "cloze", "title": "Use of English", "short": "Cloze", "en": "USE OF ENGLISH",
     "desc": "Collected: {n} questions, 0.5 points each. Read the whole text first, then judge each gap from context.",
     "range": [1, 20], "optcols": "cols-4"},
    {"id": "reading-a", "title": "Reading Comprehension (Part A)", "short": "Reading A", "en": "READING COMPREHENSION",
     "desc": "Collected: {n} questions, 2 points each. Locate the sentence first, then compare options.",
     "range": [21, 40], "optcols": "cols-1"},
    {"id": "translation", "title": "Translation", "short": "Translation", "en": "TRANSLATION",
     "desc": "Collected: {n} question. Parse the sentence, reorder, then polish.", "range": [46, 46]}
  ],
  "stats": [
    {"name": "Objective", "sections": ["cloze", "reading-a"]},
    {"name": "Subjective", "sections": ["translation"]}
  ],
  "questions": [
    {"no": 3, "section": "cloze", "type": "Cloze", "topic": "Context · Verb choice",
     "stem": "…", "options": ["…", "…", "…", "…"], "optcols": "cols-4"},
    {"no": 21, "section": "reading-a", "type": "Detail question", "topic": "Reading · Detail",
     "stem": ["Paragraph 1…", "Paragraph 2…"],
     "ask": "What does the author mean by “…” in Paragraph 2?",
     "options": ["…", "…", "…", "…"], "optcols": "cols-1"},
    {"no": 46, "section": "translation", "type": "Translation", "topic": "Long sentence · Relative clause",
     "stem": "Translate the following text into Chinese."}
  ]
}

Notes:
- "big" is the huge cover text (year / short subject name, ≤8 characters recommended);
- "lang": use "en" for English labels, or "zh" for Chinese labels (封面、目录、错题地图、重做栏);
- if a section has no wrong questions, you may omit it;
- if answers/explanations are provided separately, put them in the question's "answer" field: {"ans": "…", "why": "…", "analysis": "…", "method": "…"}; never invent them.

[6. Self-check before output]
1. No duplicate or missing question numbers inside a section; sub-questions of a set appear only in "subs", not again in "questions".
2. Double quotes inside strings are escaped as \" and newlines as \n; the JSON parses with a standard parser.
3. No correctly answered question is included, and no answer or explanation is written.
```
