# -*- coding: utf-8 -*-
"""Generic mistake-book generator: lay out any exam's wrong questions (JSON) as an A4 PDF.

One paper = one JSON file (see docs/paper-format.md):
  meta      book title, exam, paper source, footer
  sections  parts of the paper: title, description, question range, rule box
  questions items: stem, options, conditions, shared-material groups, figures, tables, optional answer

Usage:
  python tools/book.py --paper guanzong-2025          # reads papers/guanzong-2025.json
  python tools/book.py --data papers/my-paper.json    # any path
  python tools/book.py --paper my-paper --out dist/my-book.pdf --no-redo
"""
import os
import sys
import json
import argparse
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import DIST, PAPERS, fix_fonts, out_dir, chromium_kwargs

# ---------------------------------------------------------------------------
# UI labels (English by default; a paper can set "lang": "zh" for Chinese chrome)
# ---------------------------------------------------------------------------
LABELS = {
    "en": dict(
        book="MISTAKE BOOK", book_size="30pt", stamp=["R", "E", "D", "O"],
        default_exam="Exam mistake collection",
        default_tagline="Wrong answers only · No answers inside · Room to redo",
        meta_right="Mistake Book Generator · Wrong answers only · Room to redo",
        contents="Contents", contents_en="CONTENTS",
        question_nos="Questions {nos}", count_unit="questions",
        howto_title="How to use this book",
        steps=[
            ("Redo first, look later",
             "Cover the old marks, redo the question under time, and write your answer in “Redo answer”."),
            ("Name the cause, not the feeling",
             "Tick the closest one: Concept, Method, Calc, Careless, Speed, Guess. One cause per question."),
            ("Correct in one line",
             "Write the key step or the trap in “Correction” — don't copy a whole solution."),
            ("Redo again next week",
             "Tick the second circle in the Index; only then can you cross the question out."),
        ],
        quote="Mistakes are not a shame — they are a map.",
        quote_by="— Get the ones you missed right, one more time.",
        overview="Overview", overview_en="OVERVIEW",
        lead_pool="{label} has {pool} questions in total. ",
        lead_rest=("Filled numbers are the mistakes collected in this book; hollow ones are not included. "
                   "Total <b>{total}</b> items: {groups}."),
        legend_on="Collected", legend_off="Not included",
        stat_note="Collected {n} questions: {split}.",
        uncategorized="Uncategorized",
        index="Index", index_en="INDEX",
        index_lead="{n} items. Tick or date a circle each time you redo a question.",
        th_no="No.", th_sec="Section", th_topic="Type / Topic", th_redo1="Redo ①", th_redo2="Redo ②",
        th_total="Total",
        q_unit="", group_unit="Set", note_prefix="Note · ",
        shared="Shared material",
        redo_answer="Redo answer", redo_date="Date", redo_time="Time", redo_min="min", redo_cause="Cause",
        causes=["Concept", "Method", "Calc", "Careless", "Speed", "Guess"],
        redo_fix="Correction",
    ),
    "zh": dict(
        book="错题集", book_size="52pt", stamp=["错", "题", "重", "做"],
        default_exam="试卷错题整理",
        default_tagline="只收错题 · 不附答案 · 留白重做",
        meta_right="错题集生成器 · 只收错题 · 留白重做",
        contents="目录", contents_en="CONTENTS",
        question_nos="第 {nos} 题", count_unit="题",
        howto_title="怎么用这本错题集",
        steps=[
            ("先重做，再看别的", "遮住旧痕迹，按原题限时独立完成，把答案写进每题下方的「重做答案」。"),
            ("写下错因，而不是感受", "勾选最贴近的一项：概念、方法、计算、审题、速度、蒙猜。一次只归一类。"),
            ("用一句话订正", "在「订正」栏写下关键一步或易错点，不抄整段解析。"),
            ("隔周再做一遍", "在「错题索引」里给第二次重做打勾；两次都对的题，才可以从这本册子里划掉。"),
        ],
        quote="错题不是耻辱，是地图。",
        quote_by="—— 把错过的题，再做对一次。",
        overview="错题地图", overview_en="OVERVIEW",
        lead_pool="{label}共 {pool} 题。",
        lead_rest="下图中实心题号为本次整理出的错题，空心为未收录。共 <b>{total}</b> 项：{groups}。",
        legend_on="已收录错题", legend_off="未收录",
        stat_note="共收录 {n} 题：{split}。",
        uncategorized="未分类",
        index="错题索引", index_en="INDEX",
        index_lead="共 {n} 项。每重做一次，在对应圆圈内打勾或填日期。",
        th_no="题号", th_sec="模块", th_topic="题型 / 考点", th_redo1="重做 ①", th_redo2="重做 ②",
        th_total="合计",
        q_unit="题", group_unit="题组", note_prefix="原批注 · ",
        shared="共用材料",
        redo_answer="重做答案", redo_date="日期", redo_time="用时", redo_min="min", redo_cause="错因",
        causes=["概念", "方法", "计算", "审题", "速度", "蒙猜"],
        redo_fix="订正",
    ),
}

TXT = LABELS["en"]

PAPER = {}
SECTIONS = []
BY_ID = {}
QUESTIONS = []
INDEX_ROWS = []          # (no, section_short, topic)
WRONG = set()
STAT_GROUPS = []         # [{"name":..., "sections":[...]}]


def fmt_no(no):
    return f"{no:02d}" if isinstance(no, int) else str(no)


def q_nos(q):
    """Question numbers contained in a question (or group)."""
    if q.get("subs"):
        return [s["no"] for s in q["subs"]]
    return [q.get("no")]


def opt_html(i, text):
    return f'<div class="opt"><span class="ol">{chr(65 + i)}</span><span class="ot">{text}</span></div>'


def opts_block(opts, cols="cols-1"):
    items = "\n".join(opt_html(i, o) for i, o in enumerate(opts))
    return f'<div class="opts {cols}">\n{items}\n</div>'


def redo_block():
    cbs = "".join(f'<span class="cb">{c}</span>' for c in TXT["causes"])
    return f'''
    <div class="redo">
      <div class="redo-line">
        <span class="rd"><span class="k">{TXT["redo_answer"]}</span><span class="blank" style="width:15mm"></span></span>
        <span class="rd"><span class="k">{TXT["redo_date"]}</span><span class="blank" style="width:13mm"></span></span>
        <span class="rd"><span class="k">{TXT["redo_time"]}</span><span class="blank" style="width:8mm"></span><span class="k2">{TXT["redo_min"]}</span></span>
        <span class="rd causes"><span class="k">{TXT["redo_cause"]}</span>{cbs}</span>
      </div>
      <div class="redo-line">
        <span class="rd grow"><span class="k">{TXT["redo_fix"]}</span><span class="blank grow"></span></span>
      </div>
    </div>'''


def tags_html(q, sec):
    out = []
    t = q.get("type") or ""
    if t:
        out.append(f'<span class="tag tag-mod">{t}</span>')
    else:
        out.append(f'<span class="tag tag-mod">{sec.get("title", "")}</span>')
    if q.get("topic") and q["topic"] != t:
        out.append(f'<span class="tag tag-topic">{q["topic"]}</span>')
    if q.get("note"):
        out.append(f'<span class="tag tag-note">{TXT["note_prefix"]}{q["note"]}</span>')
    return "".join(out)


def _stem_block(stem):
    if isinstance(stem, list):
        return '<div class="stem">' + "".join(f'<p class="sp">{p}</p>' for p in stem) + "</div>"
    return f'<p class="stem">{stem}</p>'


def _conds_block(conds):
    c = "".join(f'<div class="cond"><span class="cl">（{i+1}）</span><span>{x}</span></div>' for i, x in enumerate(conds))
    return f'<div class="conds">{c}</div>'


def card(q, sec, redo=True):
    if q.get("subs"):
        return group_card(q, sec, redo)
    fig = f'<figure class="fig" style="width:{q.get("figw","40mm")}">{q["fig"]}</figure>' if q.get("fig") else ""
    extra = q.get("extra") or ""
    stem = _stem_block(q.get("stem", ""))
    body = f'{extra}{stem}' if q.get("extra_pos") == "before" else f'{stem}{extra}'
    if q.get("ask"):
        body += f'<p class="ask">{q["ask"]}</p>'
    if q.get("conds"):
        body += _conds_block(q["conds"])
    opts = ""
    if q.get("options"):
        opts = opts_block(q["options"], q.get("optcols") or sec.get("optcols") or "cols-1")
    return f'''
<article class="q">
  <div class="q-head">
    <div class="q-no"><span class="n">{fmt_no(q.get("no"))}</span><span class="u">{TXT["q_unit"]}</span></div>
    <div class="q-tags">{tags_html(q, sec)}</div>
  </div>
  <div class="q-content">{fig}{body}</div>
  {opts}
  {redo_block() if redo else ""}
</article>'''


def group_card(g, sec, redo=True):
    shared = []
    for p in g.get("shared", []):
        if isinstance(p, dict):
            shared.append(p["html"])
        else:
            shared.append(f'<p class="sp">{p}</p>')
    shared = "".join(shared)
    subs = []
    for s in g.get("subs", []):
        stem = f'<div class="sub-stem">{_stem_block(s["stem"])}</div>' if s.get("stem") else ""
        conds = _conds_block(s["conds"]) if s.get("conds") else ""
        opts = ""
        if s.get("options"):
            opts = opts_block(s["options"], s.get("optcols") or sec.get("optcols") or "cols-3")
        subs.append(f'''
  <div class="sub">
    <div class="sub-head"><span class="sub-no">{fmt_no(s["no"])}</span><span class="sub-ask">{s.get("ask", "")}</span></div>
    {stem}{conds}
    {opts}
    {redo_block() if redo else ""}
  </div>''')
    return f'''
<article class="q q-group">
  <div class="q-head">
    <div class="q-no"><span class="n">{g.get("no", "")}</span><span class="u">{TXT["group_unit"]}</span></div>
    <div class="q-tags">{tags_html(g, sec)}</div>
  </div>
  <div class="shared"><div class="shared-tag">{TXT["shared"]}</div>{shared}</div>
  {''.join(subs)}
</article>'''


def cells(a, b):
    out = []
    for n in range(a, b + 1):
        cls = "cell on" if n in WRONG else "cell"
        out.append(f'<span class="{cls}">{n:02d}</span>')
    return "".join(out)


def idx_rows_html():
    rows = []
    for no, mod, topic in INDEX_ROWS:
        rows.append(
            f'<tr><td class="tno">{fmt_no(no)}</td><td class="tmod">{mod}</td><td class="ttopic">{topic}</td>'
            f'<td class="c"><span class="dot"></span></td><td class="c"><span class="dot"></span></td></tr>')
    return "\n".join(rows)


def sec_head(idx, en, title, desc, count, unit=None):
    unit = TXT["count_unit"] if unit is None else unit
    return f'''
<header class="sec-head">
  <div class="sec-index">{idx}</div>
  <div class="sec-main">
    <div class="sec-kicker">{en}</div>
    <h2>{title}</h2>
    <p>{desc}</p>
  </div>
  <div class="sec-count"><b>{count}</b><span>{unit}</span></div>
</header>'''


# ---------------------------------------------------------------------------
# Normalization
# ---------------------------------------------------------------------------
def normalize(paper):
    global PAPER, SECTIONS, BY_ID, QUESTIONS, INDEX_ROWS, WRONG, STAT_GROUPS, TXT

    PAPER = dict(paper)
    TXT = LABELS.get(paper.get("lang") or "en", LABELS["en"])
    SECTIONS = []
    BY_ID = {}
    for i, s in enumerate(paper.get("sections") or []):
        s = dict(s)
        s.setdefault("id", f"s{i+1}")
        s.setdefault("title", f"Part {i+1}")
        s.setdefault("short", s["title"])
        s.setdefault("en", "")
        s.setdefault("desc", "Collected: {n} questions.")
        SECTIONS.append(s)
        BY_ID[s["id"]] = s

    QUESTIONS = []
    for raw in paper.get("questions") or []:
        q = dict(raw)
        sec_id = q.get("section")
        if sec_id is None:
            if not SECTIONS:
                raise ValueError("Paper has no sections and the question has no section field")
            sec_id = SECTIONS[0]["id"]
        q["section"] = sec_id
        if sec_id not in BY_ID:
            s = dict(id=sec_id, title=str(sec_id), short=str(sec_id), en="", desc="Collected: {n} questions.")
            SECTIONS.append(s)
            BY_ID[sec_id] = s
        QUESTIONS.append(q)

    # Sort by section order, then by question number
    order = {s["id"]: i for i, s in enumerate(SECTIONS)}
    QUESTIONS.sort(key=lambda q: (order.get(q["section"], 999),
                                  q_nos(q)[0] if isinstance(q_nos(q)[0], int) else 0))

    INDEX_ROWS = []
    for q in QUESTIONS:
        sec = BY_ID[q["section"]]
        topic = q.get("topic") or q.get("type") or ""
        if q.get("subs"):
            for s in q["subs"]:
                INDEX_ROWS.append((s["no"], sec.get("short", sec["title"]), topic))
        else:
            INDEX_ROWS.append((q.get("no"), sec.get("short", sec["title"]), topic))

    WRONG = set()
    for q in QUESTIONS:
        for n in q_nos(q):
            if isinstance(n, int):
                WRONG.add(n)

    STAT_GROUPS = paper.get("stats") or [{"name": s.get("short", s["title"]), "sections": [s["id"]]} for s in SECTIONS]


def _nos_text(nos):
    if TXT is LABELS["zh"]:
        return "、".join(fmt_no(n) for n in nos)
    return ", ".join(fmt_no(n) for n in nos)


# ---------------------------------------------------------------------------
# Page assembly
# ---------------------------------------------------------------------------
def build_html(paper, redo=True):
    normalize(paper)
    meta = PAPER
    zh = TXT is LABELS["zh"]
    big = str(meta.get("big") or meta.get("year") or "")
    title = meta.get("title") or (f"{big} 错题集".strip() if zh else f"{big} Mistake Book".strip())
    exam = meta.get("exam") or TXT["default_exam"]
    source = meta.get("paper") or ""
    subtitle = meta.get("subtitle") or exam
    tagline = meta.get("tagline") or TXT["default_tagline"]
    date = meta.get("date") or ""
    footer = meta.get("footer") or title

    sec_qs = {s["id"]: [q for q in QUESTIONS if q["section"] == s["id"]] for s in SECTIONS}
    sec_count = {sid: sum(len(q["subs"]) if q.get("subs") else 1 for q in qs) for sid, qs in sec_qs.items()}
    total = sum(sec_count.values())

    def group_count(g):
        return sum(sec_count.get(sid, 0) for sid in g["sections"])

    big_size = "150pt" if len(big) <= 4 else ("92pt" if len(big) <= 8 else "60pt")
    stamp = "".join(f"<span>{c}</span>" for c in TXT["stamp"])

    stat_html = "".join(
        f'<div class="cv-stat"><b>{group_count(g)}</b><span>{g["name"]}</span></div>' for g in STAT_GROUPS[:3])
    cover = f'''
<section class="cover">
  <div class="cv-top">
    <span class="cv-top-l">{exam}</span>
    <span class="cv-top-r">{source}</span>
  </div>
  <div class="cv-mid">
    <div class="cv-year" style="font-size:{big_size}">{big}</div>
    <div class="cv-title-row">
      <h1 class="cv-title" style="font-size:{TXT["book_size"]}">{TXT["book"]}</h1>
      <div class="cv-stamp">{stamp}</div>
    </div>
    <div class="cv-sub">{subtitle}</div>
    <div class="cv-sub2">{tagline}</div>
  </div>
  <div class="cv-bottom">
    <div class="cv-stats">
      {stat_html}
      <div class="cv-stat cv-stat-total"><b>{total}</b><span>{TXT["th_total"]}</span></div>
    </div>
    <div class="cv-meta">
      <span>{source + "　" if source else ""}{date}</span>
      <span>{TXT["meta_right"]}</span>
    </div>
  </div>
</section>'''

    toc_rows = []
    for i, s in enumerate(SECTIONS, 1):
        nos = []
        for q in sec_qs[s["id"]]:
            nos.extend(q_nos(q))
        toc_rows.append(f'''
    <div class="toc-row">
      <span class="toc-no">{i:02d}</span>
      <div class="toc-body"><div class="toc-name">{s["title"]}</div><div class="toc-desc">{TXT["question_nos"].format(nos=_nos_text(nos))}</div></div>
      <span class="toc-count"><b>{sec_count[s["id"]]}</b> {TXT["count_unit"]}</span>
    </div>''')
    steps_html = "".join(
        f'<div class="step"><span class="sn">{i}</span><div><b>{t}</b><p>{p}</p></div></div>'
        for i, (t, p) in enumerate(TXT["steps"], 1))
    toc = f'''
<section class="page toc-page">
  <div class="pt-head"><h1 class="page-title">{TXT["contents"]}</h1><span class="pt-en">{TXT["contents_en"]}</span></div>
  <div class="toc">{''.join(toc_rows)}
  </div>

  <div class="howto">
    <div class="howto-title">{TXT["howto_title"]}</div>
    <div class="howto-grid">
      {steps_html}
    </div>
  </div>

  <div class="toc-quote">
    <p>{TXT["quote"]}</p>
    <span>{TXT["quote_by"]}</span>
  </div>
</section>'''

    # Overview map: one row per section (wraps when there are many question numbers)
    map_rows = []
    for s in SECTIONS:
        qs = sec_qs[s["id"]]
        nos = []
        for q in qs:
            nos.extend(q_nos(q))
        nums = [n for n in nos if isinstance(n, int)]
        if not nos:
            continue
        if not nums or len(nums) != len(nos):
            chips = "".join(f'<span class="cell on">{n}</span>' for n in nos)
            map_rows.append(
                f'<div class="map-row"><div class="map-label"><b>{s["title"]}</b><em>{len(nos)}</em></div>'
                f'<div class="cells" style="grid-template-columns:repeat({min(len(nos), 15)},1fr)">{chips}</div></div>')
            continue
        rng = s.get("range") or [min(nums), max(nums)]
        a, b = int(rng[0]), int(rng[1])
        per = int(s.get("cells_per_row") or 15)
        chunks = []
        start = a
        while start <= b:
            end = min(start + per - 1, b)
            chunks.append(cells(start, end))
            start = end + 1
        if len(chunks) == 1:
            cell_html = f'<div class="cells" style="grid-template-columns:repeat({b - a + 1},1fr)">{chunks[0]}</div>'
            row_cls = "map-row"
        else:
            inner = "".join(
                f'<div class="cells" style="grid-template-columns:repeat({min(per, len(c))},1fr)">{c}</div>'
                for c in chunks)
            cell_html = f'<div class="cells-row">{inner}</div>'
            row_cls = "map-row split"
        map_rows.append(
            f'<div class="{row_cls}"><div class="map-label"><b>{s["title"]}</b><em>{a:02d} — {b:02d}</em></div>{cell_html}</div>')

    stat_cards = []
    for g in STAT_GROUPS:
        gsecs = [BY_ID[sid] for sid in g["sections"] if sid in BY_ID]
        gqs = [q for sid in g["sections"] for q in sec_qs.get(sid, [])]
        n_items = sum(sec_count.get(sid, 0) for sid in g["sections"])
        split = "".join(
            f'<div><b>{sec_count.get(s["id"], 0)}</b><span>{s.get("short", s["title"])}</span></div>' for s in gsecs)
        types = Counter()
        for q in gqs:
            if q.get("subs"):
                types[q.get("type") or TXT["uncategorized"]] += len(q["subs"])
            else:
                types[q.get("type") or TXT["uncategorized"]] += 1
        bars = ""
        if len(types) > max(1, len(gsecs)):
            max_bar = max(types.values()) or 1
            bars = '<div class="sc-bars">' + "".join(
                f'<div class="bar-row"><span class="bl">{k}</span><span class="bar"><i style="width:{v/max_bar*100:.0f}%"></i></span><span class="bv">{v}</span></div>'
                for k, v in types.most_common()) + "</div>"
            note = ""
        else:
            sep = "、" if zh else ", "
            note = '<p class="sc-note">' + TXT["stat_note"].format(
                n=n_items,
                split=sep.join(f'{s.get("short", s["title"])} {sec_count.get(s["id"], 0)}' for s in gsecs)) + "</p>"
        stat_cards.append(f'''
    <div class="stat-card">
      <div class="sc-title">{g["name"]} <em>{n_items}</em></div>
      <div class="sc-split">{split}</div>
      {bars}{note}
    </div>''')
    grid_cls = "stats-grid" if len(stat_cards) != 1 else "stats-grid single"

    pool = PAPER.get("pool")
    label = meta.get("paper_label") or (f"{big} 年" if zh else big)
    lead = TXT["lead_pool"].format(label=label, pool=pool) if pool else ""
    gsep = "、" if zh else ", "
    groups_txt = gsep.join(f'{g["name"]} {group_count(g)}' for g in STAT_GROUPS)
    lead += TXT["lead_rest"].format(total=total, groups=groups_txt)

    map_page = f'''
<section class="page map-page">
  <div class="pt-head"><h1 class="page-title">{TXT["overview"]}</h1><span class="pt-en">{TXT["overview_en"]}</span></div>
  <p class="lead">{lead}</p>

  <div class="map">
    {''.join(map_rows)}
    <div class="legend"><span class="lg on"></span>{TXT["legend_on"]}<span class="lg"></span>{TXT["legend_off"]}</div>
  </div>

  <div class="{grid_cls}">{''.join(stat_cards)}
  </div>
</section>'''

    index_page = f'''
<section class="page index-page">
  <div class="pt-head"><h1 class="page-title">{TXT["index"]}</h1><span class="pt-en">{TXT["index_en"]}</span></div>
  <p class="lead">{TXT["index_lead"].format(n=len(INDEX_ROWS))}</p>
  <table class="idx">
    <thead><tr><th class="c1">{TXT["th_no"]}</th><th class="c2">{TXT["th_sec"]}</th><th class="c3">{TXT["th_topic"]}</th><th class="c4">{TXT["th_redo1"]}</th><th class="c4">{TXT["th_redo2"]}</th></tr></thead>
    <tbody>
{idx_rows_html()}
    </tbody>
  </table>
</section>'''

    sec_html = []
    for i, s in enumerate(SECTIONS, 1):
        qs = sec_qs[s["id"]]
        desc = s["desc"].replace("{n}", str(sec_count[s["id"]]))
        rule = ""
        if s.get("rule"):
            r = s["rule"]
            items = "".join(f'<div><b>{a}</b><span>{b}</span></div>' for a, b in r.get("items", []))
            rule = f'''
<div class="rule-box">
  <div class="rb-title">{r.get("title", "")}</div>
  <div class="rb-list">{items}</div>
</div>'''
        cards = "".join(card(q, s, redo=redo) for q in qs)
        sec_html.append(f'''
<section class="section">
{sec_head(f"{i:02d}", s.get("en", ""), s["title"], desc, sec_count[s["id"]])}
{rule}
{cards}
</section>''')

    return f'''<!DOCTYPE html>
<html lang="{'zh-CN' if zh else 'en'}">
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>{CSS}</style>
</head>
<body>
{cover}
{toc}
{map_page}
{index_page}
{''.join(sec_html)}
</body>
</html>''', footer


# ---------------------------------------------------------------------------
# Render to PDF
# ---------------------------------------------------------------------------
def render(out_html, out_pdf, footer_text):
    from playwright.sync_api import sync_playwright
    footer = f"""
<div style="width:100%; font-family:'NSans','Microsoft YaHei',sans-serif; font-size:7pt; color:#8d8a82;
            padding:0 15mm; display:flex; justify-content:space-between; align-items:center; letter-spacing:.08em;">
  <span>{footer_text}</span>
  <span style="font-family:Georgia,serif; font-size:8pt; letter-spacing:.04em;">
    <span class="pageNumber"></span><span style="color:#c9c2b4;"> / </span><span class="totalPages"></span>
  </span>
</div>"""
    with sync_playwright() as p:
        browser = p.chromium.launch(**chromium_kwargs())
        page = browser.new_page()
        page.goto("file:///" + out_html.replace("\\", "/"))
        page.emulate_media(media="print")
        page.wait_for_timeout(1200)
        page.pdf(path=out_pdf, format="A4", print_background=True,
                 display_header_footer=True,
                 header_template="<div></div>", footer_template=footer,
                 margin={"top": "13mm", "bottom": "15mm", "left": "15mm", "right": "15mm"})
        browser.close()


def main():
    ap = argparse.ArgumentParser(description="Generic mistake-book generator: any paper JSON -> A4 PDF")
    ap.add_argument("--data", help="path to a paper JSON file")
    ap.add_argument("--paper", "--year", dest="paper", help="paper name: reads papers/<name>.json")
    ap.add_argument("--out", help="output PDF path (default: dist/<title>.pdf)")
    ap.add_argument("--title", help="override the book title")
    ap.add_argument("--no-redo", action="store_true", help="do not print the redo / correction block under each question")
    a = ap.parse_args()
    if not a.data:
        if not a.paper:
            ap.error("either --paper or --data is required")
        p = os.path.join(PAPERS, a.paper if a.paper.endswith(".json") else a.paper + ".json")
        if not os.path.exists(p):
            ap.error(f"not found: {p}")
        a.data = p
    raw = json.load(open(a.data, encoding="utf-8"))
    if a.title:
        raw["title"] = a.title
    html, footer = build_html(raw, redo=not a.no_redo)
    stem = os.path.splitext(os.path.basename(a.data))[0]
    work = out_dir("book_" + stem)
    out_html = os.path.join(work, "book.html")
    out_pdf = a.out or os.path.join(DIST, f"{raw.get('title') or stem}.pdf")
    os.makedirs(os.path.dirname(os.path.abspath(out_pdf)), exist_ok=True)
    open(out_html, "w", encoding="utf-8").write(fix_fonts(html))
    print("html written", len(html))
    render(out_html, out_pdf, footer)
    print("pdf written", out_pdf, os.path.getsize(out_pdf))


CSS = r'''
@font-face{font-family:'NSerif';src:url('file:///C:/Windows/Fonts/NotoSerifSC-VF.ttf');font-weight:200 900;font-style:normal;}
@font-face{font-family:'NSans';src:url('file:///C:/Windows/Fonts/NotoSansSC-VF.ttf');font-weight:100 900;font-style:normal;}

:root{
  --ink:#1b1c1e; --ink2:#3c4045; --muted:#7b7f86; --faint:#a8a49b;
  --red:#b13a2c; --red-deep:#8e2a1f; --red-soft:#f3e4df;
  --paper:#fbf8f1; --card:#fffefb; --line:#e4dccd; --line2:#efe9dc; --tint:#f8f4ea;
  --serif:'NSerif','STSong','SimSun',serif;
  --sans:'NSans','Microsoft YaHei','SimHei',sans-serif;
  --num:Georgia,'Times New Roman',serif;
  --math:'Cambria Math','Cambria','Times New Roman',serif;
}
*{box-sizing:border-box; -webkit-print-color-adjust:exact; print-color-adjust:exact;}
html,body{margin:0;padding:0;}
body{font-family:var(--serif); color:var(--ink); font-size:10.3pt; line-height:1.74; background:#fff;}
i{font-family:var(--math); font-style:italic; padding:0 .04em;}
sup{font-size:.68em; line-height:0; vertical-align:super; font-family:var(--math); font-style:normal;}
sub{font-size:.68em; line-height:0; vertical-align:sub; font-family:var(--math); font-style:normal;}
b{font-weight:700;}
p{margin:0;}

/* ---------------- 分数 ---------------- */
.frac{display:inline-flex; flex-direction:column; vertical-align:middle; text-align:center;
      font-size:.78em; line-height:.98; margin:0 .16em; font-family:var(--math); font-style:normal; position:relative; top:-.12em;}
.frac i{font-style:normal; padding:0 .3em;}
.frac i:first-child{border-bottom:.55pt solid currentColor; padding-bottom:.06em;}

/* ---------------- 封面 ---------------- */
.cover{position:relative; height:262mm; padding:14mm 14mm 11mm; background:var(--paper);
  border:1px solid #d5cab6; outline:1px solid #d5cab6; outline-offset:-3.4mm;
  display:flex; flex-direction:column; justify-content:space-between; break-after:page; overflow:hidden;}
.cv-top{display:flex; justify-content:space-between; align-items:center; font-family:var(--sans);
  font-size:8.2pt; letter-spacing:.16em; color:var(--ink2); padding-bottom:4mm; border-bottom:.6pt solid #cfc3ac;}
.cv-top-r{color:var(--muted);}
.cv-mid{padding-top:6mm;}
.cv-year{font-family:var(--num); font-size:150pt; line-height:.82; letter-spacing:-.035em; color:var(--ink);
  margin-left:-2.5mm; font-weight:400;}
.cv-title-row{display:flex; align-items:flex-end; justify-content:space-between; margin-top:6mm;}
.cv-title{font-family:var(--serif); font-weight:700; font-size:52pt; letter-spacing:.24em; line-height:1.1;
  margin:0; color:var(--ink);}
.cv-stamp{width:23mm; height:23mm; border:1.4pt solid var(--red); color:var(--red); display:grid;
  grid-template-columns:1fr 1fr; place-items:center; font-family:var(--serif); font-weight:700; font-size:15pt;
  line-height:1; transform:rotate(-4deg); opacity:.9; margin-right:2mm; margin-bottom:3mm; letter-spacing:0;}
.cv-stamp span{display:block;}
.cv-sub{margin-top:11mm; font-family:var(--sans); font-size:12.5pt; letter-spacing:.22em; color:var(--ink2); font-weight:500;}
.cv-sub2{margin-top:3.6mm; font-family:var(--sans); font-size:8.8pt; letter-spacing:.28em; color:var(--muted);}
.cv-sub2::before{content:""; display:inline-block; width:12mm; height:.6pt; background:var(--red); vertical-align:middle; margin-right:4mm;}
.cv-bottom{border-top:.6pt solid #cfc3ac; padding-top:5mm;}
.cv-stats{display:flex; align-items:flex-end;}
.cv-stat{padding-right:12mm; margin-right:12mm; border-right:.6pt solid #d8cdb9;}
.cv-stat b{display:block; font-family:var(--num); font-size:30pt; font-weight:400; line-height:1; color:var(--ink);}
.cv-stat span{display:block; font-family:var(--sans); font-size:8.6pt; letter-spacing:.24em; color:var(--muted); margin-top:2.4mm;}
.cv-stat-total{border-right:none; padding-right:0; margin-right:0;}
.cv-stat-total b{color:var(--red);}
.cv-meta{display:flex; justify-content:space-between; font-family:var(--sans); font-size:7.4pt; color:var(--muted);
  letter-spacing:.04em; margin-top:7mm;}

/* ---------------- 通用页面 ---------------- */
.page{padding-top:2mm;}
.pt-head{display:flex; align-items:baseline; justify-content:space-between; border-bottom:1.6pt solid var(--ink);
  padding-bottom:3.2mm; margin-bottom:7mm;}
.page-title{font-family:var(--serif); font-weight:700; font-size:26pt; letter-spacing:.2em; margin:0; line-height:1.2;}
.pt-en{font-family:var(--sans); font-size:8pt; letter-spacing:.34em; color:var(--muted);}
.lead{font-size:10pt; color:var(--ink2); margin-bottom:5mm; text-align:justify;}

/* ---------------- 目录 ---------------- */
.toc-page{break-after:page;}
.toc{border-top:.6pt solid var(--line);}
.toc-row{display:flex; align-items:center; padding:6.4mm 1mm; border-bottom:.6pt solid var(--line);}
.toc-no{font-family:var(--num); font-size:15pt; color:var(--red); width:20mm; flex:none; letter-spacing:.02em;}
.toc-body{flex:1;}
.toc-name{font-size:14.5pt; font-weight:700; letter-spacing:.06em;}
.toc-desc{font-family:var(--sans); font-size:8.4pt; color:var(--muted); margin-top:1.4mm; letter-spacing:.02em;}
.toc-count{font-family:var(--sans); font-size:8.4pt; color:var(--muted); flex:none;}
.toc-count b{font-family:var(--num); font-size:19pt; font-weight:400; color:var(--ink); margin-right:1.6mm;}
.howto{margin-top:14mm; background:var(--tint); border:1px solid var(--line); padding:7mm 8mm 6mm;}
.howto-title{font-size:11pt; font-weight:700; letter-spacing:.14em; margin-bottom:5mm;}
.howto-grid{display:grid; grid-template-columns:1fr 1fr; gap:5mm 9mm;}
.step{display:flex; gap:3mm;}
.step .sn{font-family:var(--num); font-size:11pt; color:var(--red); border:.8pt solid var(--red); width:6.4mm; height:6.4mm;
  border-radius:50%; display:inline-flex; align-items:center; justify-content:center; flex:none; margin-top:.8mm; line-height:1;}
.step b{font-family:var(--sans); font-size:9.2pt; letter-spacing:.04em; display:block; margin-bottom:.8mm;}
.step p{font-size:8.6pt; line-height:1.7; color:var(--ink2); text-align:justify;}
.toc-quote{margin-top:16mm; text-align:center; color:var(--ink2);}
.toc-quote p{font-size:15pt; letter-spacing:.24em; font-weight:700;}
.toc-quote span{display:block; margin-top:2.6mm; font-family:var(--sans); font-size:8.4pt; letter-spacing:.14em; color:var(--muted);}

/* ---------------- 错题地图 ---------------- */
.map-page{break-after:page;}
.map{border:1px solid var(--line); background:var(--card); padding:8mm 8mm 5mm; margin-bottom:9mm;}
.map-row{display:flex; align-items:center; margin-bottom:5.4mm;}
.map-label{width:54mm; flex:none;}
.map-label b{display:block; font-family:var(--sans); font-size:9pt; letter-spacing:.04em;}
.map-label em{display:block; font-family:var(--num); font-style:normal; font-size:7.6pt; color:var(--faint); letter-spacing:.12em; margin-top:.6mm;}
.cells{display:grid; gap:1.6mm; flex:1; justify-items:center;}
.c15{grid-template-columns:repeat(15,1fr);}
.c10{grid-template-columns:repeat(10,1fr);}
.c15-second{margin-top:1.6mm;}
.map-row.split{flex-wrap:wrap;}
.map-row.split .cells-row{flex:1 1 100%; margin-left:54mm;}
.cells-row{display:flex; flex-direction:column; gap:1.6mm; flex:1;}
.cell{aspect-ratio:1/1; max-width:7mm; max-height:7mm; display:flex; align-items:center; justify-content:center; font-family:var(--num); font-size:7.6pt;
  border:.6pt solid #e0d8c8; color:#bdb6a8; border-radius:1.2mm; line-height:1;}
.cell.on{background:var(--red); border-color:var(--red); color:#fff;}
.legend{display:flex; align-items:center; gap:2.4mm; font-family:var(--sans); font-size:7.8pt; color:var(--muted); margin-top:2mm;}
.lg{width:3.6mm; height:3.6mm; border-radius:.8mm; border:.6pt solid #e0d8c8; display:inline-block; margin-left:4mm;}
.lg.on{background:var(--red); border-color:var(--red); margin-left:0;}
.stats-grid{display:grid; grid-template-columns:1fr 1fr; gap:5mm;}
.stats-grid.single{grid-template-columns:1fr;}
.stat-card{border:1px solid var(--line); background:var(--card); padding:5mm 5.4mm 4.6mm;}
.sc-title{font-family:var(--sans); font-size:9pt; letter-spacing:.1em; padding-bottom:3mm; border-bottom:.6pt solid var(--line2); margin-bottom:3.4mm;}
.sc-title em{font-family:var(--num); font-style:normal; font-size:20pt; color:var(--red); float:right; line-height:1; margin-top:-2mm;}
.sc-split{display:flex; gap:4mm;}
.sc-split div{flex:1;}
.sc-split b{display:block; font-family:var(--num); font-size:19pt; font-weight:400; line-height:1.1;}
.sc-split span{display:block; font-family:var(--sans); font-size:7.6pt; color:var(--muted); margin-top:1.2mm; line-height:1.5;}
.sc-note{font-size:8.2pt; line-height:1.75; color:var(--ink2); margin-top:3.2mm; text-align:justify;}
.bar-row{display:flex; align-items:center; margin-bottom:1.8mm; font-family:var(--sans); font-size:7.6pt;}
.bl{min-width:15mm; max-width:32mm; flex:none; color:var(--ink2); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}
.bar{flex:1; height:2.4mm; background:#f0e9db; margin:0 2.4mm; border-radius:2mm; overflow:hidden;}
.bar i{display:block; height:100%; background:var(--red); opacity:.85; border-radius:2mm;}
.bv{width:4mm; text-align:right; font-family:var(--num); font-size:8.4pt; color:var(--ink);}

/* ---------------- 索引表 ---------------- */
.index-page{break-after:page;}
table.idx{width:100%; border-collapse:collapse; font-size:9pt;}
table.idx th{font-family:var(--sans); font-weight:500; font-size:7.6pt; letter-spacing:.14em; color:var(--muted);
  text-align:left; padding:0 2mm 1.8mm; border-bottom:1.2pt solid var(--ink);}
table.idx td{padding:.84mm 2mm; border-bottom:.5pt solid var(--line2); line-height:1.22; font-size:8.5pt;}
table.idx tr:nth-child(even) td{background:#fbf9f3;}
.tno{font-family:var(--num); font-size:9.2pt; color:var(--red); width:15mm;}
.tmod{font-family:var(--sans); font-size:7.8pt; color:var(--ink2); width:27mm; letter-spacing:.02em;}
.ttopic{color:var(--ink);}
table.idx .c, table.idx th.c4{text-align:center;}
th.c4{width:17mm;}
.dot{display:inline-block; width:4.2mm; height:4.2mm; border:.8pt solid #c9c1b1; border-radius:50%; vertical-align:middle;}

/* ---------------- 章节头 ---------------- */
.section{break-before:page;}
.sec-head{display:flex; align-items:flex-start; border-bottom:1.6pt solid var(--ink); padding-bottom:3.2mm; margin-bottom:3.8mm;}
.sec-index{font-family:var(--num); font-size:42pt; line-height:.9; color:var(--red); width:25mm; flex:none; letter-spacing:-.02em;}
.sec-main{flex:1; padding-top:1mm;}
.sec-kicker{font-family:var(--sans); font-size:7.2pt; letter-spacing:.3em; color:var(--muted); margin-bottom:2mm;}
.sec-main h2{font-size:21pt; font-weight:700; letter-spacing:.1em; margin:0 0 2mm; line-height:1.2;}
.sec-main p{font-size:8.6pt; color:var(--ink2); line-height:1.6; max-width:126mm;}
.sec-count{flex:none; text-align:right; padding-top:4mm;}
.sec-count b{font-family:var(--num); font-size:28pt; font-weight:400; line-height:1; color:var(--ink);}
.sec-count span{font-family:var(--sans); font-size:8pt; color:var(--muted); margin-left:1.4mm;}

/* ---------------- 统一选项 ---------------- */
.rule-box{border:1px solid var(--line); background:var(--tint); padding:3mm 5.5mm 2.6mm; margin-bottom:3.4mm; break-inside:avoid;}
.rb-title{font-family:var(--sans); font-size:8.2pt; font-weight:500; letter-spacing:.14em; margin-bottom:1.8mm; color:var(--ink2);}
.rb-list{display:grid; grid-template-columns:1fr 1fr; gap:1.2mm 6mm;}
.rb-list div{display:flex; align-items:baseline; font-size:8.9pt; line-height:1.55;}
.rb-list b{font-family:var(--num); font-weight:700; color:var(--red); width:5mm; flex:none;}

/* ---------------- 题卡 ---------------- */
.q{break-inside:avoid; border:1px solid var(--line); background:var(--card); padding:3.6mm 6.2mm 3mm; margin-bottom:3.2mm;}
.q-head{display:flex; align-items:center; justify-content:space-between; padding-bottom:1.5mm; margin-bottom:2mm; border-bottom:.6pt solid var(--line2);}
.q-no{display:flex; align-items:baseline;}
.q-no .n{font-family:var(--num); font-size:18pt; font-weight:700; color:var(--red); line-height:1; letter-spacing:.01em;}
.q-no .u{font-family:var(--sans); font-size:7.6pt; color:var(--muted); margin-left:1.6mm; letter-spacing:.1em;}
.q-tags{display:flex; flex-wrap:wrap; gap:1.6mm; justify-content:flex-end;}
.tag{font-family:var(--sans); font-size:7.1pt; letter-spacing:.05em; color:var(--muted); border:.6pt solid #ddd4c2;
  padding:.3mm 2.3mm; border-radius:4mm; line-height:1.45; white-space:nowrap;}
.tag-mod{color:var(--ink2); border-color:#cfc5b2;}
.tag-topic{color:var(--ink2); background:#faf6ec;}
.tag-note{color:var(--red-deep); border-color:#dcb3a9; border-style:dashed; background:#fbf1ee;}
.tag-score{color:var(--red-deep); border-color:#dcb3a9; background:#fbf1ee;}
.q-content{overflow:hidden;}
.fig{float:right; margin:.6mm 0 2mm 6mm; text-align:center;}
.svg-fig{width:100%; height:auto; display:block;}
.svg-t{font-family:var(--serif); font-size:12px; fill:#222;}
.svg-s{font-family:var(--sans); font-size:9px; fill:#222;}
.stem{text-align:justify; line-height:1.66;}
.stem .sp{margin-bottom:1.1mm; text-align:justify;}
.stem .sp:last-child{margin-bottom:0;}
.ask{margin-top:.8mm; font-weight:700; line-height:1.62;}
.conds{margin-top:1.8mm; background:var(--tint); border-left:2pt solid #d9c6a4; padding:1.7mm 4mm 1.5mm 3mm; font-size:10pt; line-height:1.62;}
.cond{display:flex; line-height:1.64;}
.cond .cl{flex:none; width:9mm; color:var(--ink2); font-family:var(--num);}
.opts{display:grid; gap:.6mm 6mm; margin-top:1.6mm; font-size:9.9pt; line-height:1.58;}
.cols-1{grid-template-columns:1fr;}
.cols-2{grid-template-columns:1fr 1fr;}
.cols-4{grid-template-columns:repeat(4,auto); justify-content:start; column-gap:8mm;}
.cols-3{grid-template-columns:repeat(3,auto); justify-content:start; column-gap:10mm;}
.cols-5{grid-template-columns:repeat(5,auto); justify-content:space-between; padding:0 1mm;}
.opt{display:flex; align-items:center;}
.ol{font-family:var(--num); font-weight:700; width:5.4mm; flex:none; color:var(--ink);}
.ot{flex:1; text-align:justify; padding-top:.2mm;}
.cols-5 .ot{flex:none;}

/* ---------------- 表格 ---------------- */
.tbl{border-collapse:collapse; font-size:9pt; line-height:1.35;}
.tbl th, .tbl td{border:.6pt solid #c9c0b0; text-align:center; padding:.9mm 1.6mm;}
.tbl thead th{font-family:var(--sans); font-weight:500; font-size:8pt; background:var(--tint); color:var(--ink2);}
.tbl .tl{text-align:left; padding-left:2.2mm;}
.tbl-44{width:100%; margin:1.8mm 0 1.6mm;}
.tbl-44 td, .tbl-44 th{padding:1.1mm 1.4mm;}
.tbl-44 .tc{width:24mm;}
.tbl-49{float:right; margin:0 0 2mm 6mm; width:48mm;}
.tbl-49 td{width:9mm; height:9mm; padding:0; font-size:11pt; vertical-align:middle;}
.tbl-49 .circ{font-family:var(--num); font-size:10pt;}
.tbl-54{width:100%; margin:1.8mm 0 1.6mm; font-size:8.4pt;}
.tbl-54 thead th{padding:1.1mm .6mm;}
.tbl-54 .th-row{width:20mm; background:var(--tint); font-weight:400; text-align:center; padding:.8mm .4mm;}
.tbl-54 .th-row b{display:block; font-family:var(--sans); font-size:8pt; font-weight:500;}
.tbl-54 .th-row em{display:block; font-family:var(--num); font-style:normal; font-size:6.6pt; color:var(--muted);}
.tbl-54 td{padding:1.2mm .8mm; line-height:1.35;}
.tbl-54 td small{display:block; font-size:7pt; color:var(--ink2);}
.tbl-54 td.off{background:#dfe9f0; color:var(--ink2);}
.tbl-54 .corner{position:relative; width:20mm; height:11mm; background:var(--tint);}
.tbl-54 .corner span{position:absolute; font-size:7pt; font-weight:400; color:var(--ink2);}
.tbl-54 .corner span:first-child{left:1.4mm; bottom:1mm;}
.tbl-54 .corner span:last-child{right:1.4mm; top:1mm;}

/* ---------------- 重做栏 ---------------- */
.redo{margin-top:1.9mm; border-top:.6pt dashed #d6cbb7; padding-top:1.5mm; font-family:var(--sans); font-size:7.4pt; color:var(--muted); line-height:1.45;}
.redo-line{display:flex; flex-wrap:wrap; align-items:center; gap:1mm 6.5mm; min-height:4.1mm;}
.redo-line + .redo-line{margin-top:.7mm;}
.rd{display:inline-flex; align-items:center; gap:1.4mm; white-space:nowrap;}
.rd.grow{flex:1; min-width:100%;}
.rd.grow .blank{flex:1;}
.k{letter-spacing:.08em; color:var(--muted);}
.k2{color:var(--faint); font-family:var(--num); font-size:7pt;}
.blank{display:inline-block; height:2.9mm; border-bottom:.6pt solid #b9b1a2; vertical-align:-.4mm;}
.cb{display:inline-flex; align-items:center; gap:1mm; margin-right:1.6mm; color:var(--ink2);}
.cb::before{content:""; width:2.5mm; height:2.5mm; border:.6pt solid #a9a08f; display:inline-block; border-radius:.4mm;}
.causes{gap:1.4mm;}

/* ---------------- 题组 ---------------- */
.q-group .shared{background:var(--tint); border-left:2pt solid #d9c6a4; padding:2.2mm 4mm 1.8mm; margin-bottom:2.4mm;}
.shared-tag{font-family:var(--sans); font-size:7.2pt; letter-spacing:.16em; color:var(--red-deep); margin-bottom:1.4mm;}
.shared .sp{margin-bottom:.6mm; font-size:10pt; line-height:1.6;}
.sub{border-top:.6pt solid var(--line2); padding-top:2mm;}
.sub + .sub{margin-top:2mm;}
.sub-head{display:flex; align-items:baseline; gap:2.4mm;}
.sub-no{font-family:var(--num); font-size:13pt; font-weight:700; color:var(--red); line-height:1; flex:none;}
.sub-ask{font-weight:700; text-align:justify;}
.sub .opts{margin-top:1.4mm;}
.sub-stem{margin-top:1mm;}
.sub-stem .stem{font-size:10pt;}

/* ---------------- 分页控制 ---------------- */
.q-pb{break-before:page;}
'''

if __name__ == "__main__":
    main()
