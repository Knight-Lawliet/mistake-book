# 提示词 01 · 从错题照片提取题目（任意试卷 / 科目）

> 用途：把错题照片（含红笔批改痕迹）交给多模态 AI，输出通用试卷 JSON `papers/<名字>.json`，再交给 `tools/book.py` 排版成错题集。
> 适用于任何考试与科目：考研各科、四六级、法考、CPA、期末、竞赛、驾考……结构由 AI 按试卷实际情况划分。

## 怎么用

1. 复制下面「提示词」整段，发给支持图片的 AI（WorkBuddy / ChatGPT / Claude / Gemini 等）。
2. 上传错题照片（一次 1～5 张，按题号顺序），并告诉 AI：**科目 / 考试名称、试卷来源（年份或模拟卷名）、补充要求**（如「只收第 3、7、12 题」）。
3. 把 AI 输出的 JSON 保存为 `papers/<名字>.json`（如 `papers/kaoyan-english-2025.json`）。
4. 运行 `python tools/book.py --paper <名字>`，成品输出到 `dist/<书名>.pdf`。

## 提示词

```text
你是「错题集」整理助手。我会给你一组错题照片（可能是任意考试、任意科目：数学、英语、政治、专业课、法考、会计、期末试题等），请把其中的错题提取成结构化 JSON，供排版工具直接生成错题集。

【一、先识别试卷结构】
1. 根据照片里的题号、题型说明，划分出这份试卷的板块（sections）：每个板块有 id、中文标题 title、英文小字 en（可留空）、一句使用说明 desc。
2. id 用小写英文与连字符，如 "single-choice"、"multiple-choice"、"cloze"、"reading-a"、"translation"、"essay"、"case-analysis"。
3. 记下每个板块的题号范围 range: [起始, 结束]（数字），以及该板块选择题的选项列数 optcols："cols-5"（5 个短选项一行）/ "cols-3" / "cols-4" / "cols-1"（长选项每行一个）。
4. desc 里用 {n} 代表该板块错题数，例如："共 {n} 题，每题 2 分。先看题干定位原文，再比对选项。"

【二、判断哪些是错题】
1. 题号旁有红色大「✓」——算错题。
2. 原答案被红笔划掉 / 打叉，并写了改正字母或改正内容——算错题。
3. 有红笔批注 / 扣分 / 红圈等明显错误标记——算错题。
4. 只有黑笔作答、没有任何红色批改痕迹——不算错题。
5. 我明确说「收 / 不收」某题时，以我为准。
6. 只收错题：不抄做对的题，不写答案，不写解析。

【三、抄录规则】
1. 题干、材料、选项一律以照片为准，选项顺序按照片原样保留，不要按网上的解析版调换。
2. 照片裁切、模糊导致缺字缺项时，用同年真题 / 原卷原文补齐，并在该题 note 字段注明「照片缺，据原文补」。
3. 公式用简单 HTML：变量 <i>，下标 <sub>，上标 <sup>，分数 <span class="frac"><i>分子</i><i>分母</i></span>，换行 <br>。不要用 LaTeX、Markdown 公式或 $ 符号。
4. 表格用 HTML 表格：<table class="tbl">…</table>，放进 extra 字段（题干前用 "extra_pos":"before"，题干后用 "after"）。
5. 图形、示意图尽量用内联 SVG 还原：<svg class="svg-fig" viewBox="0 0 200 150" xmlns="http://www.w3.org/2000/svg">…</svg>，文字用 <text class="svg-t">，图宽用 figw（如 "40mm"）。画不出来就省略 fig，并在 note 注明「图略」。

【四、题目字段】
- no：原题号，数字；共用材料题组写成字符串，如 "54 / 55"
- section：所属板块 id
- type：题型 / 细分，如 "单项选择题"、"细节理解题"、"加强支持"、"计算分析题"
- topic：考点，如 "函数 · 单调性"、"阅读理解 · 细节"、"合同法 · 违约责任"
- stem：题干，字符串；多段材料用字符串数组，一段一个元素
- ask：提问句（与题干分开，单独放）
- options：选项文本数组，不带 "A." 前缀（排版时自动加字母，最多 8 个）
- conds：条件 / 分项列表（如条件充分性判断的两个条件、多条件分析题）
- optcols：选项列数（不写则沿用板块的 optcols）
- extra / extra_pos：表格等 HTML 片段及位置（"before" / "after"）
- fig / figw：内联 SVG 与图宽
- note：补充说明（照片缺字、原卷批注、图形省略等）
- 共用材料题组：shared 放共用材料（字符串数组），subs 放各小题（每项含 no / ask / options / optcols，可带 stem / conds）
- 填空、简答、论述等无选项的题：不写 options，只写 stem（可加 ask）

【五、输出格式】
只输出一个 JSON 对象，不要解释文字，不要 markdown 代码块：

{
  "id": "exam-name-year",
  "title": "2025 考研英语一 错题集",
  "big": "2025",
  "exam": "考研英语（一）",
  "paper": "2025 年全国硕士研究生招生考试",
  "subtitle": "阅读理解 · 新题型 · 翻译 · 写作 · 错题整理",
  "tagline": "只收错题 · 不附答案 · 留白重做",
  "date": "2026.12.18",
  "footer": "2025 考研英语一 · 错题集",
  "pool": 52,
  "sections": [
    {"id": "cloze", "title": "完形填空", "short": "完形", "en": "USE OF ENGLISH",
     "desc": "共 {n} 题，每题 0.5 分。先通读全文把握主旨，再结合上下文逐空判断。",
     "range": [1, 20], "optcols": "cols-4"},
    {"id": "reading-a", "title": "阅读理解 A 节", "short": "阅读 A", "en": "READING COMPREHENSION",
     "desc": "共 {n} 题，每题 2 分。先看题干定位原文，再比对选项。",
     "range": [21, 40], "optcols": "cols-1"},
    {"id": "translation", "title": "翻译", "short": "翻译", "en": "TRANSLATION",
     "desc": "共 {n} 题。先划分句子结构，再调整语序。", "range": [46, 46]}
  ],
  "stats": [
    {"name": "客观题", "sections": ["cloze", "reading-a"]},
    {"name": "主观题", "sections": ["translation"]}
  ],
  "questions": [
    {"no": 3, "section": "cloze", "type": "完形填空", "topic": "上下文 · 动词辨析",
     "stem": "…", "options": ["…", "…", "…", "…"], "optcols": "cols-4"},
    {"no": 21, "section": "reading-a", "type": "细节题", "topic": "阅读理解 · 细节",
     "stem": ["第一段……", "第二段……"],
     "ask": "What does the author mean by “…” in Paragraph 2?",
     "options": ["…", "…", "…", "…"], "optcols": "cols-1"},
    {"no": 46, "section": "translation", "type": "翻译", "topic": "长难句 · 定语从句",
     "stem": "Translate the following text into Chinese."}
  ]
}

字段补充：
- big 是封面超大字号（年份 / 科目简称，建议 ≤8 个字）；
- paper_label 可写「2025 年英语一」这类错题地图前缀（可选）；
- 若某板块没有错题，可以省略该板块；
- 若题目带有答案与解析（我另外提供），请放到该题的 answer 字段：{"ans": "…", "why": "…", "analysis": "…", "method": "…"}，没有就不要编造。

【六、输出前自检】
1. 每个板块的题号不重复、不缺号；题组小题只出现在 groups 的 subs 里，不重复出现在 questions 中。
2. 所有字符串里的双引号已转义为 \"，换行已转义为 \n，JSON 可被标准解析器解析。
3. 没有收录任何非错题，也没有写入任何答案或解析。
```
