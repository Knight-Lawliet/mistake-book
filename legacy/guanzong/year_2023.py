# -*- coding: utf-8 -*-
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools")
sys.path.insert(0, _TOOLS)
from paths import DIST, fix_fonts, out_dir, chromium_kwargs
from load import load_content

_mod = load_content(2023)
MATH_A, MATH_B, LOGIC = _mod.MATH_A, _mod.MATH_B, _mod.LOGIC

BASE = out_dir("year_2023")
OUT_HTML = os.path.join(BASE, "错题集.html")
OUT_PDF = os.path.join(DIST, "2023管综错题集.pdf")

TOTAL = len(MATH_A) + len(MATH_B) + sum(len(q["subs"]) if "subs" in q else 1 for q in LOGIC)


def esc(s):
    return s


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
    page_cls = " q-pb" if q["no"] in (11,) else ""
    if mode == "mathA":
        body = f'<p class="stem">{q["stem"]}</p>'
        opts = opts_block(q["opts"], q.get("optcols", "cols-5"))
    elif mode == "mathB":
        conds = "".join(f'<div class="cond"><span class="cl">（{i+1}）</span><span>{c}</span></div>' for i, c in enumerate(q["conds"]))
        body = f'<p class="stem">{q["stem"]}</p><div class="conds">{conds}</div>'
        opts = ""
    else:
        paras = "".join(f'<p class="sp">{p}</p>' for p in q["stem"])
        body = f'<div class="stem">{paras}</div><p class="ask">{q["ask"]}</p>'
        opts = opts_block(q["opts"], q.get("optcols", "cols-1"))
    return f'''
<article class="q{page_cls}">
  <div class="q-head">
    <div class="q-no"><span class="n">{q["no"]:02d}</span><span class="u">题</span></div>
    <div class="q-tags">{tags_html(q)}</div>
  </div>
  <div class="q-content">{fig}{body}</div>
  {opts}
  {redo_block()}
</article>'''


def group_card(g):
    shared = "".join(f'<p class="sp">{p}</p>' for p in g["shared"])
    subs = []
    for s in g["subs"]:
        subs.append(f'''
  <div class="sub">
    <div class="sub-head"><span class="sub-no">{s["no"]}</span><span class="sub-ask">{s["ask"]}</span></div>
    {opts_block(s["opts"], s.get("optcols", "cols-3"))}
    {redo_block()}
  </div>''')
    label = g.get("label") or "·".join(str(s["no"]) for s in g["subs"])
    return f'''
<article class="q q-group">
  <div class="q-head">
    <div class="q-no"><span class="n">{label}</span><span class="u">题组</span></div>
    <div class="q-tags">{tags_html(g)}</div>
  </div>
  <div class="shared"><div class="shared-tag">共用题干</div>{shared}</div>
  {''.join(subs)}
</article>'''


def writing_card(w):
    paras = "".join(f'<p>{p}</p>' for p in w["paras"])
    hint = f'<p class="w-hint">{w["hint"]}</p>' if w.get("hint") else ""
    score = f'<span class="tag tag-score">{w["score"]}</span>' if w.get("score") else ""
    return f'''
<article class="q q-writing">
  <div class="q-head">
    <div class="q-no"><span class="n">{w["no"]:02d}</span><span class="u">题</span></div>
    <div class="q-tags"><span class="tag tag-mod">{w["mod"]}</span>{score}</div>
  </div>
  <p class="w-prompt">{w["prompt"]}</p>
  {hint}
  <div class="material">
    <div class="mat-label">材料</div>
    {paras}
  </div>
  <div class="rw">
    <div class="rw-title">重写记录</div>
    <div class="rw-row"><span class="k">拟题</span><span class="blank grow"></span></div>
    <div class="rw-row"><span class="k">立意 / 分论点</span><span class="blank grow"></span></div>
    <div class="rw-row"><span class="k"></span><span class="blank grow"></span></div>
    <div class="rw-row"><span class="k"></span><span class="blank grow"></span></div>
    <div class="rw-row"><span class="k"></span><span class="blank grow"></span></div>
    <div class="rw-row"><span class="k"></span><span class="blank grow"></span></div>
    <div class="rw-row"><span class="k">用时 / 得分</span><span class="blank" style="width:20mm"></span><span class="k2">min</span><span class="blank" style="width:18mm;margin-left:8mm"></span><span class="k2">分</span></div>
  </div>
</article>'''


# ---------------------------------------------------------------------------
# 汇总数据
# ---------------------------------------------------------------------------
index_rows = []
for q in MATH_A:
    index_rows.append((q["no"], "数学 · 求解", q["topic"]))
for q in MATH_B:
    index_rows.append((q["no"], "数学 · 条件", q["topic"]))
for item in LOGIC:
    if "subs" in item:
        for s in item["subs"]:
            index_rows.append((s["no"], "逻辑", item["topic"]))
    else:
        index_rows.append((item["no"], "逻辑", item["topic"]))
index_rows.sort(key=lambda r: r[0])

WRONG = set(r[0] for r in index_rows)

# 逻辑题型统计
from collections import Counter
logic_kinds = Counter()
for item in LOGIC:
    if "subs" in item:
        for _ in item["subs"]:
            logic_kinds[item["kind"]] += 1
    else:
        logic_kinds[item["kind"]] += 1
LOGIC_BARS = [(k, logic_kinds[k]) for k in ["加强支持", "削弱质疑", "综合推理", "分析推理", "形式逻辑", "解释评价"] if logic_kinds[k]]
assert sum(v for _, v in LOGIC_BARS) == 13
assert len(index_rows) == 28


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


# ---------------------------------------------------------------------------
# 页面拼装
# ---------------------------------------------------------------------------
cover = f'''
<section class="cover">
  <div class="cv-top">
    <span class="cv-top-l">199 管理类联考 · 综合能力</span>
    <span class="cv-top-r">2023 年全国硕士研究生招生考试</span>
  </div>
  <div class="cv-mid">
    <div class="cv-year">2023</div>
    <div class="cv-title-row">
      <h1 class="cv-title">错题集</h1>
      <div class="cv-stamp"><span>错</span><span>题</span><span>重</span><span>做</span></div>
    </div>
    <div class="cv-sub">管理类联考综合能力 · 真题错题整理</div>
    <div class="cv-sub2">只收错题 · 不附答案 · 留白重做</div>
  </div>
  <div class="cv-bottom">
    <div class="cv-stats">
      <div class="cv-stat"><b>15</b><span>数学</span></div>
      <div class="cv-stat"><b>13</b><span>逻辑</span></div>
      <div class="cv-stat cv-stat-total"><b>28</b><span>合计</span></div>
    </div>
    <div class="cv-meta">
      <span>原卷：2023 年管理类专业学位联考综合能力试题（科目代码 199）</span>
      <span>整理于 2026.12.18</span>
    </div>
  </div>
</section>'''

toc = '''
<section class="page toc-page">
  <div class="pt-head"><h1 class="page-title">目录</h1><span class="pt-en">CONTENTS</span></div>
  <div class="toc">
    <div class="toc-row">
      <span class="toc-no">01</span>
      <div class="toc-body"><div class="toc-name">数学 · 问题求解</div><div class="toc-desc">第 01、05、07、09、12、13 题</div></div>
      <span class="toc-count"><b>6</b> 题</span>
    </div>
    <div class="toc-row">
      <span class="toc-no">02</span>
      <div class="toc-body"><div class="toc-name">数学 · 条件充分性判断</div><div class="toc-desc">第 16、17、18、20、21、22、23、24、25 题</div></div>
      <span class="toc-count"><b>9</b> 题</span>
    </div>
    <div class="toc-row">
      <span class="toc-no">03</span>
      <div class="toc-body"><div class="toc-name">逻辑推理</div><div class="toc-desc">第 26、28、34、39、43、44、45、46、48、49、50、52、54 题</div></div>
      <span class="toc-count"><b>13</b> 题</span>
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

MAXX = max(v for _, v in LOGIC_BARS)
bars = "".join(
    f'<div class="bar-row"><span class="bl">{name}</span><span class="bar"><i style="width:{v/MAXX*100:.0f}%"></i></span><span class="bv">{v}</span></div>'
    for name, v in LOGIC_BARS)

map_page = f'''
<section class="page map-page">
  <div class="pt-head"><h1 class="page-title">错题地图</h1><span class="pt-en">OVERVIEW</span></div>
  <p class="lead">2023 年管综共 57 题。下图中实心题号为本次依据原卷批改痕迹整理出的错题，空心为未收录。共 <b>28</b> 项：数学 15 题、逻辑 13 题。</p>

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
      <div class="sc-title">数学 <em>15</em></div>
      <div class="sc-split"><div><b>6</b><span>问题求解</span></div><div><b>9</b><span>条件充分性判断</span></div></div>
      <p class="sc-note">失分集中在「条件充分性判断」：10 题中收录 9 题（16—18、20—25），仅第 19 题未错。重做时优先练这一题型，把「单独 / 联合」的判断依据写清楚。</p>
    </div>
    <div class="stat-card">
      <div class="sc-title">逻辑 <em>13</em></div>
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


def logic_cards():
    out = []
    for item in LOGIC:
        if "subs" in item:
            out.append(group_card(item))
        else:
            out.append(card(item, "logic"))
    return "\n".join(out)


sec1 = f'''
<section class="section">
{sec_head("01", "MATHEMATICS · PROBLEM SOLVING", "数学 · 问题求解", "共 6 题，每题 3 分。选项较短，建议每题限时 2 分钟，答案与订正直接写在题下留白处。", 6)}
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
{sec_head("02", "MATHEMATICS · DATA SUFFICIENCY", "数学 · 条件充分性判断", "共 9 题，每题 3 分。先看题干结论，再分别检验条件（1）（2）；订正时写清判断依据，而不是只写字母。", 9)}
{rule_box}
{"".join(card(q, "mathB") for q in MATH_B)}
</section>'''

sec3 = f'''
<section class="section">
{sec_head("03", "LOGIC · CRITICAL REASONING", "逻辑推理", "共 13 题，每题 2 分。题干较长，先圈出结论与关键词，再逐项比对；第 46、54 题含共用材料。", 13)}
{logic_cards()}
</section>'''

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
sub{font-size:.66em; line-height:0; vertical-align:sub; font-family:var(--math); font-style:normal;}
b{font-weight:700;}
p{margin:0;}

/* ---------------- 分数 ---------------- */
.frac{display:inline-flex; flex-direction:column; vertical-align:middle; text-align:center;
      font-size:.78em; line-height:.98; margin:0 .16em; font-family:var(--math); font-style:normal; position:relative; top:-.12em;}
.frac i{font-style:normal; padding:0 .3em;}
.frac i:first-child{border-bottom:.55pt solid currentColor; padding-bottom:.06em;}
.frac i i{font-style:italic; padding:0 .03em;}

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
table.idx td{padding:1.22mm 2mm; border-bottom:.5pt solid var(--line2); line-height:1.36; font-size:9pt;}
table.idx tr:nth-child(even) td{background:#fbf9f3;}
.tno{font-family:var(--num); font-size:10pt; color:var(--red); width:15mm;}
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

/* ---------------- 写作 ---------------- */
.w-prompt{font-weight:700; text-align:justify;}
.w-hint{font-size:8.6pt; color:var(--muted); line-height:1.7; margin-top:1mm; text-align:justify;}
.material{margin-top:3.4mm; border:1px solid var(--line); background:#fdfbf5; padding:4.6mm 6mm 4mm; position:relative;}
.mat-label{position:absolute; top:-2.6mm; left:4mm; background:#fdfbf5; padding:0 2mm; font-family:var(--sans);
  font-size:7.2pt; letter-spacing:.24em; color:var(--red-deep);}
.material p{text-indent:2em; text-align:justify; line-height:1.9; font-size:10.1pt; margin-bottom:1.2mm;}
.material p:last-child{margin-bottom:0;}
.rw{margin-top:4mm; border-top:.6pt dashed #d6cbb7; padding-top:3mm;}
.rw-title{font-family:var(--sans); font-size:7.6pt; letter-spacing:.16em; color:var(--red-deep); margin-bottom:2.4mm;}
.rw-row{display:flex; align-items:flex-end; gap:2.4mm; min-height:8.2mm; font-family:var(--sans); font-size:7.6pt; color:var(--muted);}
.rw-row .k{width:23mm; flex:none; padding-bottom:1mm;}
.rw-row .blank{height:4mm;}
.rw-row .blank.grow{flex:1;}

/* ---------------- 分页控制 / 写作自检 ---------------- */
.q-pb{break-before:page;}
.selfcheck{margin-top:4mm; border:1px solid var(--line); background:var(--card); padding:4.4mm 6mm 4mm; break-inside:avoid;}
.sc2-head{display:flex; align-items:baseline; justify-content:space-between; border-bottom:.6pt solid var(--line2); padding-bottom:2.2mm; margin-bottom:1.4mm;}
.sc2-head span{font-family:var(--sans); font-size:8.4pt; font-weight:500; letter-spacing:.12em; color:var(--ink2);}
.sc2-head em{font-family:var(--sans); font-style:normal; font-size:7.4pt; color:var(--muted);}
.sc2-row{display:flex; align-items:center; padding:1.5mm 0; border-bottom:.5pt dotted #e2d9c8; font-size:9.2pt;}
.sc2-row .c1{flex:1; color:var(--ink);}
.sc2-row .rt{width:24mm; text-align:right; font-family:var(--sans); font-size:8pt; color:var(--muted);}
.sc2-memo{margin-top:3.6mm;}
.sc2-memo-title{font-family:var(--sans); font-size:7.6pt; letter-spacing:.15em; color:var(--red-deep); margin-bottom:3.2mm;}
.sc2-line{border-bottom:.6pt solid #c9c0b0; height:7.8mm;}
'''

HTML = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>2023 管综错题集</title>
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

open(OUT_HTML, "w", encoding="utf-8").write(fix_fonts(HTML))
print("html written", len(HTML))

# ---------------------------------------------------------------------------
# 渲染 PDF
# ---------------------------------------------------------------------------
from playwright.sync_api import sync_playwright

FOOTER = """
<div style="width:100%; font-family:'NSans','Microsoft YaHei',sans-serif; font-size:7pt; color:#8d8a82;
            padding:0 15mm; display:flex; justify-content:space-between; align-items:center; letter-spacing:.08em;">
  <span>2023 管综 · 错题集</span>
  <span style="font-family:Georgia,serif; font-size:8pt; letter-spacing:.04em;">
    <span class="pageNumber"></span><span style="color:#c9c2b4;"> / </span><span class="totalPages"></span>
  </span>
</div>"""

with sync_playwright() as p:
    browser = p.chromium.launch(**chromium_kwargs())
    page = browser.new_page()
    page.goto("file:///" + OUT_HTML.replace("\\", "/"))
    page.emulate_media(media="print")
    page.wait_for_timeout(1200)
    page.pdf(path=OUT_PDF, format="A4", print_background=True,
             display_header_footer=True,
             header_template="<div></div>", footer_template=FOOTER,
             margin={"top": "13mm", "bottom": "15mm", "left": "15mm", "right": "15mm"})
    browser.close()
print("pdf written", OUT_PDF, os.path.getsize(OUT_PDF))
