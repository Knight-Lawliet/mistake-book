# Prompt 02 · Let AI write answers, explanations and general methods (any exam, any subject)

> Purpose: give a paper JSON (or a list of questions) to an AI and get back, for every question, an answer + key point + full analysis + general method + optional figure, to store in each question's `answer` field.

## How to use

1. Send the questions from `papers/<name>.json` (or stems + options listed by number) together with the prompt below to an AI, 10–25 questions per batch.
2. Ask for JSON only; paste each result into the matching question's `"answer"` field (or save separately and merge).
3. For math / logic / calculation questions, ask the AI to solve independently and verify (substitute, test values, brute force); flag uncertain answers for manual review.

## Prompt

```text
You are a tutor for this subject. Write the answer and a full explanation for every question below (the subject and question types follow the content; do not assume multiple choice).

[1. Output format]
Output ONE JSON object only (no prose, no markdown fences). Keys are question numbers (strings); values are answer objects:

{
  "1": {
    "ans": "E",
    "why": "one-line key point (under 30 words)",
    "analysis": "<p>Part 1: full analysis</p>",
    "method": "Part 2: general method for this question type",
    "fig": "<svg …> (optional)"
  }
}

[2. Content requirements]
1. ans:
   - multiple choice: a single uppercase letter (A–E or A–D, matching the number of options);
   - fill-in-the-blank: the final answer (separate multiple blanks with "; ");
   - short answer / essay / calculation: the key points of a model answer (bulleted, under 80 words).
2. why: one sentence explaining "why this one / what the key step is", e.g. "5r/6, i.e. r − r/6 (only the lower hemisphere displaces water)".
3. analysis (Part 1 · full analysis, about 150–350 words):
   - give the complete reasoning / calculation / argument chain, not just the conclusion; put key steps in <ul class="steps"><li>…</li></ul>.
   - for multiple choice, end with <div class="tip"><b>Common trap:</b>…</div> explaining why the other options are wrong, or the easiest trap to fall into.
   - for subjective questions, end with <div class="tip"><b>Marking points:</b>…</div> listing the steps / keywords examiners look for.
   - allowed tags: <p> <b> <i> <ul> <ol> <li> <sub> <sup> <div class="tip"> <br>. No Markdown, no LaTeX, no $.
4. method (Part 2 · general method, about 80–200 words):
   - structure: "Signal → Fixed steps → Traps"; describe how to solve this whole class of questions, not a repeat of this question.
   - plain text or simple HTML; separate paragraphs with newlines.
5. fig (optional): for geometry, function graphs, free-body diagrams, flowcharts, argument maps, tables — add an inline SVG:
   <svg class="svg-fig" viewBox="0 0 260 170" xmlns="http://www.w3.org/2000/svg">…</svg>, labels as <text>, accent color #b13a2c, lines #222.
   If you cannot draw it well, omit "fig"; do not force it.

[3. Accuracy requirements]
1. Solve independently first, then verify by another method (substitution, test values, estimation, units, boundary cases).
2. For multiple choice, judge every option: justify the correct one and explain why each distractor is wrong; for multi-select questions list all correct options.
3. If you are unsure, do not make things up: give your best answer and append "(unsure)" to "why".
4. Output only the requested question numbers — no extras, no omissions.
```
