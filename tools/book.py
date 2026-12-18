# -*- coding: utf-8 -*-
"""通用单年错题集生成器：把任意符合格式的错题数据（JSON / Python）排版成 A4 PDF。

用法：
  python tools/book.py --year 2026                 # 自动找 data/questions/2026.json 或 .py
  python tools/book.py --data my.json              # 任意数据文件
  python tools/book.py --data my.json --out dist/我的错题集.pdf
  python tools/book.py --year 2025 --title "2025 管综错题集（二刷）"

数据格式见 docs/data-format.md 与 prompts/01-extract-questions.md。
"""
import os
import sys
import json
import argparse
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import DIST, QUESTIONS, fix_fonts, out_dir, chromium_kwargs

# 由 build_html() 填充的全局状态（供 cells / idx_rows_html 等模板函数使用）
YEAR = ""
TITLE = ""
SOURCE = ""
POOL = 57
MATH_A, MATH_B, LOGIC, GROUPS = [], [], [], []
LOGIC_TOTAL = TOTAL = 0
index_rows = []
WRONG = set()
LOGIC_BARS = []


def opt_html(i, text):
    return f'<div class="opt"><span class="ol">{chr(65 + i)}</span><span class="ot">{text}</span></div>'


def opts_block(opts, cols="cols-1"):
    items = "\n".join(opt_html(i, o) for i, o in enumerate(opts))
    return f'<div class="opts {cols}">\n{items}\n</div>'


def redo_block():
    causes = ["概念", "方法", "计算", "审题", "速度", "蒙猜"]
    cbs = "".join(f'<span class="cb">{c}</span>' for c in causes)
    return f'''
    <div class="redo">
      <div class="redo-line">
        <span class="rd"><span class="k">重做答案</span><span class="blank" style="width:15mm"></span></span>
        <span class="rd"><span class="k">日期</span><span class="blank" style="width:13mm"></span></span>
        <span class="rd"><span class="k">用时</span><span class="blank" style="width:8mm"></span><span class="k2">min</span></span>
        <span class="rd causes"><span class="k">错因</span>{cbs}</span>
      </div>
      <div class="redo-line">
        <span class="rd grow"><span class="k">订正</span><span class="blank grow"></span></span>
      </div>
    </div>'''


def tags_html(q):
    out = [f'<span class="tag tag-mod">{q["mod"]}</span>']
    if q.get("kind") and q["kind"] not in q["mod"]:
        out.append(f'<span class="tag">{q["kind"]}</span>')
    if q.get("topic") and q["topic"] != q.get("kind"):
        out.append(f'<span class="tag tag-topic">{q["topic"]}</span>')
    if q.get("note"):
        out.append(f'<span class="tag tag-note">原批注 · {q["note"]}</span>')
    return "".join(out)


def card(q, mode="logic"):
    fig = f'<figure class="fig" style="width:{q.get("figw","40mm")}">{q["fig"]}</figure>' if q.get("fig") else ""
    if mode == "mathA":
        body = f'<p class="stem">{q["stem"]}</p>'
        opts = opts_block(q["opts"], q.get("optcols", "cols-5"))
    elif mode == "mathB":
        conds = "".join(f'<div class="cond"><span class="cl">（{i+1}）</span><span>{c}</span></div>' for i, c in enumerate(q["conds"]))
        body = f'<p class="stem">{q["stem"]}</p><div class="conds">{conds}</div>'
        opts = ""
    else:
        extra = q.get("extra") or ""
        paras = "".join(f'<p class="sp">{p}</p>' for p in q["stem"])
        if q.get("extra_pos") == "before":
            body = f'{extra}<div class="stem">{paras}</div><p class="ask">{q["ask"]}</p>'
        else:
            body = f'<div class="stem">{paras}</div>{extra}<p class="ask">{q["ask"]}</p>'
        opts = opts_block(q["opts"], q.get("optcols", "cols-1"))
    return f'''
<article class="q">
  <div class="q-head">
    <div class="q-no"><span class="n">{q["no"]:02d}</span><span class="u">题</span></div>
    <div class="q-tags">{tags_html(q)}</div>
  </div>
  <div class="q-content">{fig}{body}</div>
  {opts}
  {redo_block()}
</article>'''


def group_card(g):
    shared = []
    for p in g["shared"]:
        if isinstance(p, dict):
            shared.append(p["html"])
        else:
            shared.append(f'<p class="sp">{p}</p>')
    shared = "".join(shared)
    subs = []
    for s in g["subs"]:
        subs.append(f'''
  <div class="sub">
    <div class="sub-head"><span class="sub-no">{s["no"]}</span><span class="sub-ask">{s["ask"]}</span></div>
    {opts_block(s["opts"], s.get("optcols", "cols-3"))}
    {redo_block()}
  </div>''')
    return f'''
<article class="q q-group">
  <div class="q-head">
    <div class="q-no"><span class="n">{g["no"]}</span><span class="u">题组</span></div>
    <div class="q-tags">{tags_html(g)}</div>
  </div>
  <div class="shared"><div class="shared-tag">共用题干</div>{shared}</div>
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
    for i, (no, mod, topic) in enumerate(index_rows):
        rows.append(
            f'<tr><td class="tno">{no:02d}</td><td class="tmod">{mod}</td><td class="ttopic">{topic}</td>'
            f'<td class="c"><span class="dot"></span></td><td class="c"><span class="dot"></span></td></tr>')
    return "\n".join(rows)


def sec_head(idx, en, title, desc, count, unit="题"):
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
# 数据读取与归一化
# ---------------------------------------------------------------------------
def _load_raw(path):
    """读取 JSON 或 data/questions/<name>.py（content 模块）。"""
    if path.endswith(".json"):
        return json.load(open(path, encoding="utf-8"))
    from load import load_content
    name = os.path.splitext(os.path.basename(path))[0]
    mod = load_content(name)
    raw = dict(
        year=int(name) if name.isdigit() else name,
        math_a=getattr(mod, "MATH_A", []),
        math_b=getattr(mod, "MATH_B", []),
        logic=getattr(mod, "LOGIC", []),
        groups=list(getattr(mod, "GROUPS", [])),
    )
    g = getattr(mod, "GROUP_54_55", None)
    if g and g not in raw["groups"]:          # 2025 的 GROUPS 里已含 GROUP_54_55，避免重复
        raw["groups"].append(g)
    return raw


def _logic_stem(q):
    stem = q.get("stem", [])
    if isinstance(stem, str):
        return [stem]
    return list(stem)


def normalize(raw):
    """把任意来源的题目统一成 math_a / math_b / logic / groups 四个列表。"""
    math_a = []
    for q in raw.get("math_a", []):
        q = dict(q)
        q.setdefault("mod", "数学 · 问题求解")
        q.setdefault("kind", "问题求解")
        q.setdefault("topic", "")
        q.setdefault("optcols", "cols-5")
        math_a.append(q)
    math_b = []
    for q in raw.get("math_b", []):
        q = dict(q)
        q.setdefault("mod", "数学 · 条件充分性判断")
        q.setdefault("kind", "条件充分性判断")
        q.setdefault("topic", "")
        math_b.append(q)
    logic, groups = [], []
    for q in raw.get("logic", []):
        if "subs" in q:                       # 题组写在 logic 里的写法（如 2023）
            groups.append(dict(q))
            continue
        q = dict(q)
        q.setdefault("mod", "逻辑推理")
        q.setdefault("kind", "逻辑推理")
        q.setdefault("topic", "")
        q["stem"] = _logic_stem(q)
        q.setdefault("optcols", "cols-1")
        logic.append(q)
    for g in raw.get("groups", []):
        g = dict(g)
        g.setdefault("mod", "逻辑推理")
        g.setdefault("kind", "逻辑推理")
        g.setdefault("topic", "")
        g.setdefault("no", " / ".join(f"{s['no']:02d}" for s in g["subs"]))
        groups.append(g)
    return dict(year=raw.get("year"), title=raw.get("title"), source=raw.get("source"),
                pool=raw.get("pool"), math_a=math_a, math_b=math_b, logic=logic, groups=groups)


def _nos(items):
    return "、".join(f"{q['no']:02d}" for q in items)


# ---------------------------------------------------------------------------
# 页面拼装
# ---------------------------------------------------------------------------
def build_html(raw):
    global YEAR, TITLE, SOURCE, POOL, MATH_A, MATH_B, LOGIC, GROUPS, LOGIC_TOTAL, TOTAL
    global index_rows, WRONG, LOGIC_BARS

    d = normalize(raw)
    YEAR = d["year"] or ""
    TITLE = d["title"] or f"{YEAR} 管综错题集".strip()
    SOURCE = d["source"] or (f"{YEAR} 年全国硕士研究生招生考试" if YEAR else "管理类联考 · 综合能力")
    POOL = int(d["pool"] or 57)
    MATH_A, MATH_B, LOGIC, GROUPS = d["math_a"], d["math_b"], d["logic"], d["groups"]
    LOGIC_TOTAL = len(LOGIC) + sum(len(g["subs"]) for g in GROUPS)
    TOTAL = len(MATH_A) + len(MATH_B) + LOGIC_TOTAL

    index_rows = []
    for q in MATH_A:
        index_rows.append((q["no"], "数学 · 求解", q.get("topic", "")))
    for q in MATH_B:
        index_rows.append((q["no"], "数学 · 条件", q.get("topic", "")))
    for q in LOGIC:
        index_rows.append((q["no"], "逻辑", q.get("topic", "")))
    for g in GROUPS:
        for s in g["subs"]:
            index_rows.append((s["no"], "逻辑", g.get("topic", "")))
    index_rows.sort(key=lambda r: r[0])
    WRONG = set(r[0] for r in index_rows)

    logic_kinds = Counter()
    for q in LOGIC:
        logic_kinds[q.get("kind") or "逻辑推理"] += 1
    for g in GROUPS:
        logic_kinds[g.get("kind") or "逻辑推理"] += len(g["subs"])
    LOGIC_BARS = [(k, logic_kinds[k]) for k in sorted(logic_kinds, key=lambda k: -logic_kinds[k])]

    cover = f'''
<section class="cover">
  <div class="cv-top">
    <span class="cv-top-l">199 管理类联考 · 综合能力</span>
    <span class="cv-top-r">{SOURCE}</span>
  </div>
  <div class="cv-mid">
    <div class="cv-year">{YEAR}</div>
    <div class="cv-title-row">
      <h1 class="cv-title">错题集</h1>
      <div class="cv-stamp"><span>错</span><span>题</span><span>重</span><span>做</span></div>
    </div>
    <div class="cv-sub">管理类联考综合能力 · 真题错题整理</div>
    <div class="cv-sub2">只收错题 · 不附答案 · 留白重做</div>
  </div>
  <div class="cv-bottom">
    <div class="cv-stats">
      <div class="cv-stat"><b>{len(MATH_A) + len(MATH_B)}</b><span>数学</span></div>
      <div class="cv-stat"><b>{LOGIC_TOTAL}</b><span>逻辑</span></div>
      <div class="cv-stat cv-stat-total"><b>{TOTAL}</b><span>合计</span></div>
    </div>
    <div class="cv-meta">
      <span>原卷：{SOURCE}（科目代码 199）</span>
      <span>管综错题集生成器 · 只收错题 · 留白重做</span>
    </div>
  </div>
</section>'''

    toc = f'''
<section class="page toc-page">
  <div class="pt-head"><h1 class="page-title">目录</h1><span class="pt-en">CONTENTS</span></div>
  <div class="toc">
    <div class="toc-row">
      <span class="toc-no">01</span>
      <div class="toc-body"><div class="toc-name">数学 · 问题求解</div><div class="toc-desc">第 {_nos(MATH_A)} 题</div></div>
      <span class="toc-count"><b>{len(MATH_A)}</b> 题</span>
    </div>
    <div class="toc-row">
      <span class="toc-no">02</span>
      <div class="toc-body"><div class="toc-name">数学 · 条件充分性判断</div><div class="toc-desc">第 {_nos(MATH_B)} 题</div></div>
      <span class="toc-count"><b>{len(MATH_B)}</b> 题</span>
    </div>
    <div class="toc-row">
      <span class="toc-no">03</span>
      <div class="toc-body"><div class="toc-name">逻辑推理</div><div class="toc-desc">第 {_nos(LOGIC + [s for g in GROUPS for s in g["subs"]])} 题</div></div>
      <span class="toc-count"><b>{LOGIC_TOTAL}</b> 题</span>
    </div>
  </div>

  <div class="howto">
    <div class="howto-title">怎么用这本错题集</div>
    <div class="howto-grid">
      <div class="step"><span class="sn">1</span><div><b>先重做，再看别的</b><p>遮住旧痕迹，按原题限时独立完成，把答案写进每题下方的「重做答案」。</p></div></div>
      <div class="step"><span class="sn">2</span><div><b>写下错因，而不是感受</b><p>勾选最贴近的一项：概念、方法、计算、审题、速度、蒙猜。一次只归一类。</p></div></div>
      <div class="step"><span class="sn">3</span><div><b>用一句话订正</b><p>在「订正」栏写下关键一步或易错点，不抄整段解析。</p></div></div>
      <div class="step"><span class="sn">4</span><div><b>隔周再做一遍</b><p>在「错题索引」里给第二次重做打勾；两次都对的题，才可以从这本册子里划掉。</p></div></div>
    </div>
  </div>

  <div class="toc-quote">
    <p>错题不是耻辱，是地图。</p>
    <span>—— 把错过的题，再做对一次。</span>
  </div>
</section>'''

    max_bar = max(v for _, v in LOGIC_BARS) if LOGIC_BARS else 1
    bars = "".join(
        f'<div class="bar-row"><span class="bl">{name}</span><span class="bar"><i style="width:{v/max_bar*100:.0f}%"></i></span><span class="bv">{v}</span></div>'
        for name, v in LOGIC_BARS)

    map_page = f'''
<section class="page map-page">
  <div class="pt-head"><h1 class="page-title">错题地图</h1><span class="pt-en">OVERVIEW</span></div>
  <p class="lead">{YEAR} 年管综共 {POOL} 题。下图中实心题号为本次整理出的错题，空心为未收录。共 <b>{TOTAL}</b> 项：数学 {len(MATH_A) + len(MATH_B)} 题、逻辑 {LOGIC_TOTAL} 题。</p>

  <div class="map">
    <div class="map-row">
      <div class="map-label"><b>数学 · 问题求解</b><em>01 — 15</em></div>
      <div class="cells c15">{cells(1,15)}</div>
    </div>
    <div class="map-row">
      <div class="map-label"><b>数学 · 条件充分性判断</b><em>16 — 25</em></div>
      <div class="cells c10">{cells(16,25)}</div>
    </div>
    <div class="map-row">
      <div class="map-label"><b>逻辑推理</b><em>26 — 55</em></div>
      <div class="cells c15">{cells(26,40)}</div>
      <div class="cells c15 c15-second">{cells(41,55)}</div>
    </div>
    <div class="legend"><span class="lg on"></span>已收录错题<span class="lg"></span>未收录</div>
  </div>

  <div class="stats-grid">
    <div class="stat-card">
      <div class="sc-title">数学 <em>{len(MATH_A) + len(MATH_B)}</em></div>
      <div class="sc-split"><div><b>{len(MATH_A)}</b><span>问题求解</span></div><div><b>{len(MATH_B)}</b><span>条件充分性判断</span></div></div>
      <p class="sc-note">数学共收录 {len(MATH_A) + len(MATH_B)} 题：问题求解 {len(MATH_A)} 题、条件充分性判断 {len(MATH_B)} 题。重做时先复盘错得最多的题型，把「单独 / 联合」的判断依据写清楚。</p>
    </div>
    <div class="stat-card">
      <div class="sc-title">逻辑 <em>{LOGIC_TOTAL}</em></div>
      <div class="sc-bars">{bars}</div>
    </div>
  </div>
</section>'''

    index_page = f'''
<section class="page index-page">
  <div class="pt-head"><h1 class="page-title">错题索引</h1><span class="pt-en">INDEX</span></div>
  <p class="lead">共 {len(index_rows)} 项。每重做一次，在对应圆圈内打勾或填日期。</p>
  <table class="idx">
    <thead><tr><th class="c1">题号</th><th class="c2">模块</th><th class="c3">题型 / 考点</th><th class="c4">重做 ①</th><th class="c4">重做 ②</th></tr></thead>
    <tbody>
{idx_rows_html()}
    </tbody>
  </table>
</section>'''

    sec1 = f'''
<section class="section">
{sec_head("01", "MATHEMATICS · PROBLEM SOLVING", "数学 · 问题求解", f"共 {len(MATH_A)} 题，每题 3 分。选项较短，建议每题限时 2 分钟，答案与订正直接写在题下留白处。", len(MATH_A))}
{"".join(card(q, "mathA") for q in MATH_A)}
</section>'''

    rule_box = '''
<div class="rule-box">
  <div class="rb-title">条件充分性判断 · 统一选项</div>
  <div class="rb-list">
    <div><b>A</b><span>条件（1）充分，但条件（2）不充分</span></div>
    <div><b>B</b><span>条件（2）充分，但条件（1）不充分</span></div>
    <div><b>C</b><span>条件（1）和（2）单独都不充分，但联合起来充分</span></div>
    <div><b>D</b><span>条件（1）充分，条件（2）也充分</span></div>
    <div><b>E</b><span>条件（1）和（2）单独都不充分，联合起来也不充分</span></div>
  </div>
</div>'''

    sec2 = f'''
<section class="section">
{sec_head("02", "MATHEMATICS · DATA SUFFICIENCY", "数学 · 条件充分性判断", f"共 {len(MATH_B)} 题，每题 3 分。先看题干结论，再分别检验条件（1）（2）；订正时写清判断依据，而不是只写字母。", len(MATH_B))}
{rule_box}
{"".join(card(q, "mathB") for q in MATH_B)}
</section>'''

    logic_items = [(q["no"], "single", q) for q in LOGIC] + [(g["subs"][0]["no"], "group", g) for g in GROUPS]
    logic_items.sort(key=lambda x: x[0])
    logic_html = "".join(card(x[2], "logic") if x[1] == "single" else group_card(x[2]) for x in logic_items)

    sec3 = f'''
<section class="section">
{sec_head("03", "LOGIC · CRITICAL REASONING", "逻辑推理", f"共 {LOGIC_TOTAL} 题，每题 2 分。题干较长，先圈出结论与关键词，再逐项比对。", LOGIC_TOTAL)}
{logic_html}
</section>'''

    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>{TITLE}</title>
<style>{CSS}</style>
</head>
<body>
{cover}
{toc}
{map_page}
{index_page}
{sec1}
{sec2}
{sec3}
</body>
</html>'''


# ---------------------------------------------------------------------------
# 渲染 PDF
# ---------------------------------------------------------------------------
def render(out_html, out_pdf):
    from playwright.sync_api import sync_playwright
    footer = f"""
<div style="width:100%; font-family:'NSans','Microsoft YaHei',sans-serif; font-size:7pt; color:#8d8a82;
            padding:0 15mm; display:flex; justify-content:space-between; align-items:center; letter-spacing:.08em;">
  <span>{YEAR} 管综 · 错题集</span>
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
    ap = argparse.ArgumentParser(description="通用单年错题集生成器（管综 199）")
    ap.add_argument("--data", help="数据文件（data/questions/*.json 或 .py）")
    ap.add_argument("--year", help="年份/名称，自动查找 data/questions/<year>.json 或 .py")
    ap.add_argument("--out", help="输出 PDF 路径（默认 dist/<年份>管综错题集.pdf）")
    ap.add_argument("--title", help="覆盖书名")
    a = ap.parse_args()
    if not a.data:
        if not a.year:
            ap.error("需要 --data 或 --year")
        for ext in (".json", ".py"):
            p = os.path.join(QUESTIONS, a.year + ext)
            if os.path.exists(p):
                a.data = p
                break
        else:
            ap.error(f"找不到 data/questions/{a.year}.json 或 .py")
    raw = _load_raw(a.data)
    if a.year and not raw.get("year"):
        raw["year"] = a.year
    if a.title:
        raw["title"] = a.title
    html = build_html(raw)
    stem = os.path.splitext(os.path.basename(a.data))[0]
    work = out_dir("book_" + stem)
    out_html = os.path.join(work, "错题集.html")
    out_pdf = a.out or os.path.join(DIST, f"{YEAR or stem}管综错题集.pdf")
    os.makedirs(os.path.dirname(os.path.abspath(out_pdf)), exist_ok=True)
    open(out_html, "w", encoding="utf-8").write(fix_fonts(html))
    print("html written", len(html))
    render(out_html, out_pdf)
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
.cells{display:grid; gap:1.6mm; flex:1;}
.c15{grid-template-columns:repeat(15,1fr);}
.c10{grid-template-columns:repeat(10,1fr);}
.c15-second{margin-top:1.6mm;}
.map-row:nth-child(3){flex-wrap:wrap;}
.map-row:nth-child(3) .cells{flex:1 1 100%; margin-left:54mm;}
.cell{aspect-ratio:1/1; display:flex; align-items:center; justify-content:center; font-family:var(--num); font-size:7.6pt;
  border:.6pt solid #e0d8c8; color:#bdb6a8; border-radius:1.2mm; line-height:1;}
.cell.on{background:var(--red); border-color:var(--red); color:#fff;}
.legend{display:flex; align-items:center; gap:2.4mm; font-family:var(--sans); font-size:7.8pt; color:var(--muted); margin-top:2mm;}
.lg{width:3.6mm; height:3.6mm; border-radius:.8mm; border:.6pt solid #e0d8c8; display:inline-block; margin-left:4mm;}
.lg.on{background:var(--red); border-color:var(--red); margin-left:0;}
.stats-grid{display:grid; grid-template-columns:1fr 1fr; gap:5mm;}
.stat-card{border:1px solid var(--line); background:var(--card); padding:5mm 5.4mm 4.6mm;}
.sc-title{font-family:var(--sans); font-size:9pt; letter-spacing:.1em; padding-bottom:3mm; border-bottom:.6pt solid var(--line2); margin-bottom:3.4mm;}
.sc-title em{font-family:var(--num); font-style:normal; font-size:20pt; color:var(--red); float:right; line-height:1; margin-top:-2mm;}
.sc-split{display:flex; gap:4mm;}
.sc-split div{flex:1;}
.sc-split b{display:block; font-family:var(--num); font-size:19pt; font-weight:400; line-height:1.1;}
.sc-split span{display:block; font-family:var(--sans); font-size:7.6pt; color:var(--muted); margin-top:1.2mm; line-height:1.5;}
.sc-note{font-size:8.2pt; line-height:1.75; color:var(--ink2); margin-top:3.2mm; text-align:justify;}
.bar-row{display:flex; align-items:center; margin-bottom:1.8mm; font-family:var(--sans); font-size:7.6pt;}
.bl{width:15mm; flex:none; color:var(--ink2);}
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

/* ---------------- 分页控制 ---------------- */
.q-pb{break-before:page;}
'''

if __name__ == "__main__":
    main()
