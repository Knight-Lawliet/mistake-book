# -*- coding: utf-8 -*-
"""管综错题集 · 做题版（五卷合订）
把 2017 / 2020 / 2023 / 2024 / 2025 五份错题集按题型归并、组内乱序，重排成一本方便落笔的做题册。
"""
import os, sys, re, json, random
from collections import Counter, OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
_TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools")
sys.path.insert(0, _TOOLS)
from load import load_all, YEARS
from paths import DIST, RUN_FONT_SRC, fix_fonts, out_dir, chromium_kwargs

WORK = out_dir("workbook_bw")
OUT_PDF = os.path.join(DIST, "管综错题集·做题版（五卷合订）·黑白打印成册版.pdf")
OUT_HTML = os.path.join(WORK, "黑白打印版.html")
TMP_PDF = os.path.join(WORK, "_pass1.pdf")

SEED = 20261218

# ---------------------------------------------------------------------------
# 题型分组
# ---------------------------------------------------------------------------
SECTIONS = [
    dict(id="01", kinds=["问题求解"], title="数学 · 问题求解", en="MATHEMATICS · PROBLEM SOLVING",
         short="问题求解", work=32,
         desc="共 {n} 题，每题 3 分。五个年份的题已打乱混排；把关键步骤、草稿写在题下解题区，答案涂在题号右侧。"),
    dict(id="02", kinds=["条件充分性判断"], title="数学 · 条件充分性判断", en="MATHEMATICS · DATA SUFFICIENCY",
         short="条件判断", work=26, rule=True,
         desc="共 {n} 题，每题 3 分。先分别判断条件（1）（2）是否单独充分，再看联合；推导与反例写在题下解题区。"),
    dict(id="03", kinds=["形式逻辑"], title="逻辑 · 形式逻辑", en="LOGIC · FORMAL REASONING",
         short="形式逻辑", work=22,
         desc="共 {n} 题，每题 2 分。先把题干改写成逻辑式（→、∧、∨），再逐项对照；注意「只有……才」的推出方向。"),
    dict(id="04", kinds=["加强支持"], title="逻辑 · 加强支持", en="LOGIC · STRENGTHEN",
         short="加强支持", work=22,
         desc="共 {n} 题，每题 2 分。先圈出结论与论据，再看选项从哪条路支持：搭桥、因果、必要性、排除他因……留意「除哪项外」的选非问法。"),
    dict(id="05", kinds=["削弱质疑"], title="逻辑 · 削弱质疑", en="LOGIC · WEAKEN",
         short="削弱质疑", work=22,
         desc="共 {n} 题，每题 2 分。先锁定要削弱的结论，再找切断论证链的选项；「选非」题同样先判方向。"),
    dict(id="06", kinds=["解释评价", "论证评价"], title="逻辑 · 解释与论证评价", en="LOGIC · EXPLANATION & EVALUATION",
         short="解释论证", work=22,
         desc="共 {n} 题，每题 2 分。解释题要同时容得下题干的矛盾两面；论证评价题先提炼双方主张，再找针锋相对的焦点。"),
    dict(id="07", kinds=["推论题"], title="逻辑 · 推论题", en="LOGIC · INFERENCE",
         short="推论题", work=22,
         desc="共 {n} 题，每题 2 分。结论必须由题干必然推出；用排除法划掉推不出、过度推断、偷换概念的选项。"),
    dict(id="08", kinds=["综合推理"], title="逻辑 · 综合推理", en="LOGIC · INTEGRATED REASONING",
         short="综合推理", work=28,
         desc="共 {n} 题（含 {g} 个题组），每题 2 分。条件多，先把对象和维度列成表；确定信息先用，假言命题优先串联或找矛盾。"),
    dict(id="09", kinds=["分析推理"], title="逻辑 · 分析推理", en="LOGIC · ANALYTICAL REASONING",
         short="分析推理", work=34,
         desc="共 {n} 题（含 {g} 个题组），每题 2 分。先分对象与维度，能画表就画表；「只有……才」「若……则」先翻译，再排序或分组。"),
]

UNITS = load_all()
for sec in SECTIONS:
    sec["units"] = [u for u in UNITS if u["kind"] in sec["kinds"]]

_assigned = sum(len(s["units"]) for s in SECTIONS)
assert _assigned == len(UNITS), (_assigned, len(UNITS))
for sec in SECTIONS:
    for u in sec["units"]:
        assert u["kind"] in sec["kinds"]


def n_items(units):
    return sum(len(u["payload"]["subs"]) if u["mode"] == "group" else 1 for u in units)


# ---------------------------------------------------------------------------
# 组内乱序：同一年份不相邻（尽量），固定随机种子可复现
# ---------------------------------------------------------------------------
def shuffle_units(units, seed):
    rng = random.Random(seed)
    arr = units[:]
    if len(arr) <= 2:
        rng.shuffle(arr)
        return arr
    for _ in range(5000):
        rng.shuffle(arr)
        if all(arr[i]["year"] != arr[i - 1]["year"] for i in range(1, len(arr))):
            return arr
    # 放宽：允许极少数相邻同年
    for _ in range(2000):
        rng.shuffle(arr)
        bad = sum(1 for i in range(1, len(arr)) if arr[i]["year"] == arr[i - 1]["year"])
        if bad <= 1:
            return arr
    return arr


for i, sec in enumerate(SECTIONS):
    sec["order"] = shuffle_units(sec["units"], SEED + i * 131)

# 连续编号
n = 0
ALL_ITEMS = []  # 每道小题一条：nums/年份/原题号/题型/考点
for sec in SECTIONS:
    sec["nums"] = []
    for u in sec["order"]:
        if u["mode"] == "group":
            u["nums"] = []
            for s in u["payload"]["subs"]:
                n += 1
                u["nums"].append(n)
                ALL_ITEMS.append(dict(num=n, year=u["year"], orig=f"{s['no']:02d}", kind=u["kind"],
                                      topic=u["topic"], sec=sec["id"], group=True))
        else:
            n += 1
            u["nums"] = [n]
            ALL_ITEMS.append(dict(num=n, year=u["year"], orig=u["orig"], kind=u["kind"],
                                  topic=u["topic"], sec=sec["id"], group=False))
        sec["nums"].extend(u["nums"])
    sec["count"] = len(sec["nums"])
    sec["groups"] = sum(1 for u in sec["order"] if u["mode"] == "group")

N_TOTAL = n
assert N_TOTAL == 133

N_MA = SECTIONS[0]["count"]
N_MB = SECTIONS[1]["count"]
N_MATH = N_MA + N_MB
N_LOGIC = N_TOTAL - N_MATH

# 每年分布
YEAR_STAT = OrderedDict()
for y in YEARS:
    m = sum(1 for it in ALL_ITEMS if it["year"] == y and it["kind"] in ("问题求解", "条件充分性判断"))
    l = sum(1 for it in ALL_ITEMS if it["year"] == y and it["kind"] not in ("问题求解", "条件充分性判断"))
    YEAR_STAT[y] = (m, l)

# 乱序校验 + 记录
ORDER_LOG = []
for sec in SECTIONS:
    seq = []
    for u in sec["order"]:
        if u["mode"] == "group":
            seq.append(f"{u['nums'][0]:02d}-{u['nums'][-1]:02d}({u['year']}·{u['orig']})")
        else:
            seq.append(f"{u['nums'][0]:02d}({u['year']}·{u['orig']})")
    ORDER_LOG.append(f"[{sec['id']} {sec['title']}] " + "  ".join(seq))
open(os.path.join(WORK, "order.txt"), "w", encoding="utf-8").write("\n\n".join(ORDER_LOG))


# ---------------------------------------------------------------------------
# 基础片段
# ---------------------------------------------------------------------------
def esc(s):
    return s


def opt_html(i, text):
    return f'<div class="opt"><span class="ol">{chr(65 + i)}</span><span class="ot">{text}</span></div>'


def opts_block(opts, cols="cols-1"):
    items = "\n".join(opt_html(i, o) for i, o in enumerate(opts))
    return f'<div class="opts {cols}">\n{items}\n</div>'


def ans_block():
    bubs = "".join(f'<span class="bub">{c}</span>' for c in "ABCDE")
    return f'<div class="ans"><span class="ans-k">答案</span>{bubs}</div>'


def work_block(height, label="解题区"):
    return (f'<div class="work" style="height:{height}mm">'
            f'<span class="work-tag">{label}</span></div>')


def stem_flow(s, pclass="sp"):
    """把可能内嵌 <table> 的题干片段拆成 段落 + 表格 + 段落。"""
    if "<table" not in s:
        return f'<p class="{pclass}">{s}</p>'
    out = []
    rest = s
    while "<table" in rest:
        before, rest = rest.split("<table", 1)
        if before.strip():
            out.append(f'<p class="{pclass}">{before}</p>')
        if "</table>" in rest:
            tbl, rest = rest.split("</table>", 1)
            out.append("<table" + tbl + "</table>")
        else:
            out.append("<table" + rest)
            rest = ""
    if rest.strip():
        out.append(f'<p class="{pclass}">{rest}</p>')
    return "".join(out)


def fig_html(q, cls="fig"):
    if q.get("fig"):
        return f'<figure class="{cls}" style="width:{q.get("figw", "40mm")}">{q["fig"]}</figure>'
    return ""


# ---------------------------------------------------------------------------
# 题卡
# ---------------------------------------------------------------------------
def card_single(u, sec):
    q = u["payload"]
    num = u["nums"][0]
    mode = u["mode"]
    fig = fig_html(q)
    if mode == "mathA":
        body = f'<div class="q-content">{fig}<div class="body">{stem_flow(q["stem"], "stem")}</div></div>'
        opts = opts_block(q["opts"], q.get("optcols", "cols-5"))
    elif mode == "mathB":
        conds = "".join(f'<div class="cond"><span class="cl">（{i + 1}）</span><span>{c}</span></div>'
                        for i, c in enumerate(q["conds"]))
        body = (f'<div class="q-content">{fig}<div class="body">'
                f'<p class="stem">{q["stem"]}</p><div class="conds">{conds}</div></div></div>')
        opts = ""
    else:
        paras = "".join(stem_flow(p, "sp") for p in q["stem"])
        stem_html = f'<div class="stem">{paras}</div>'
        extra = q.get("extra") or ""
        if extra and q.get("extra_pos") == "before":
            inner = extra + stem_html + f'<p class="ask">{q["ask"]}</p>'
        elif extra:
            inner = stem_html + extra + f'<p class="ask">{q["ask"]}</p>'
        else:
            inner = stem_html + f'<p class="ask">{q["ask"]}</p>'
        body = f'<div class="q-content">{fig}{inner}</div>'
        opts = opts_block(q["opts"], q.get("optcols", "cols-1"))
    work = work_block(sec["work"], "解题区")
    return f'''
<article class="q q-{mode}" data-no="{num:02d}">
  <div class="q-head">
    <div class="q-id"><span class="n">{num:02d}</span><span class="u">题</span></div>
    {ans_block()}
  </div>
  {body}
  {opts}
  {work}
</article>'''


def card_group(u, sec):
    g = u["payload"]
    nums = u["nums"]
    a, b = nums[0], nums[-1]
    shared = []
    for p in g["shared"]:
        if isinstance(p, dict):
            shared.append(p["html"])
        else:
            shared.append(stem_flow(p, "sp"))
    shared_html = "".join(shared)
    subs = []
    for s, num in zip(g["subs"], nums):
        subs.append(f'''
  <div class="sub">
    <div class="sub-head">
      <div class="sub-id"><span class="sub-no">{num:02d}</span><span class="sub-ask">{s["ask"]}</span></div>
      {ans_block()}
    </div>
    {opts_block(s["opts"], s.get("optcols", "cols-3"))}
  </div>''')
    return f'''
<article class="q q-group" data-no="{a:02d}-{b:02d}">
  <div class="q-head">
    <div class="q-id"><span class="n n-range">{a:02d} · {b:02d}</span><span class="u">题组</span></div>
    <span class="grp-note">两题共用题干 · {len(nums)} 小题</span>
  </div>
  <div class="shared"><div class="shared-tag">共用题干</div>{shared_html}</div>
  {''.join(subs)}
  {work_block(46, "解题区")}
</article>'''


def sec_head(sec):
    cnt = sec["count"]
    g = sec["groups"]
    desc = sec["desc"].format(n=cnt, g=g)
    rng = f'{sec["nums"][0]:02d} — {sec["nums"][-1]:02d}' if cnt > 1 else f'{sec["nums"][0]:02d}'
    return f'''
<header class="sec-head">
  <div class="sec-index">{sec["id"]}</div>
  <div class="sec-main">
    <div class="sec-kicker">{sec["en"]}</div>
    <h2>{sec["title"]}</h2>
    <p>{desc}</p>
  </div>
  <div class="sec-count"><b>{cnt}</b><span>题</span><em>{rng}</em></div>
</header>'''


RULE_BOX = '''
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


# ---------------------------------------------------------------------------
# 前置页
# ---------------------------------------------------------------------------
COVER = f'''
<section class="cover">
  <div class="cv-frame">
    <div class="cv-top">
      <span class="cv-top-l">199 管理类联考 · 综合能力</span>
      <span class="cv-top-r">2017 · 2020 · 2023 · 2024 · 2025</span>
    </div>
    <div class="cv-mid">
      <div class="cv-year">133<small>题</small></div>
      <div class="cv-title-row">
        <h1 class="cv-title">错题集</h1>
        <div class="cv-stamp"><span>做</span><span>题</span><span>版</span></div>
      </div>
      <div class="cv-sub">五卷合订 · 同型归并 · 组内乱序</div>
      <div class="cv-sub2">只收错题 · 不附答案 · 留白重做</div>
    </div>
    <div class="cv-bottom">
      <div class="cv-stats">
        <div class="cv-stat"><b>{N_MATH}</b><span>数学</span></div>
        <div class="cv-stat"><b>{N_LOGIC}</b><span>逻辑</span></div>
        <div class="cv-stat cv-stat-total"><b>{N_TOTAL}</b><span>合计</span></div>
        <div class="cv-mix">数学：问题求解 {N_MA} 题 · 条件充分性判断 {N_MB} 题<br>逻辑：七类题型 {N_LOGIC} 题，按题型分组</div>
      </div>
      <div class="cv-meta">
        <span>原卷：2017、2020、2023、2024、2025 年管理类专业学位联考综合能力试题（科目代码 199）</span>
        <span>黑白打印装订版 · 双面印刷 · 整理于 2026.12.18</span>
      </div>
    </div>
  </div>
</section>'''

HOWTO = f'''
<section class="page howto-page">
  <div class="pt-head"><h1 class="page-title">使用说明</h1><span class="pt-en">HOW TO USE</span></div>
  <p class="lead">这本册子收录 2017、2020、2023、2024、2025 五份错题集里的全部题目，共 <b>{N_TOTAL}</b> 题：数学 {N_MATH} 题、逻辑 {N_LOGIC} 题。所有题目按题型重新归并，<b>同一题型内打乱年份顺序</b>，题面也不再标注年份与原题号——让你凭题目本身的特征去认它，而不是凭「这是哪年哪题」的记忆。</p>

  <div class="howto">
    <div class="howto-title">四步用法</div>
    <div class="howto-grid">
      <div class="step"><span class="sn">1</span><div><b>按题型，一组一组刷</b><p>每次挑一个题型连续做完，再换下一个。组内年份已打乱，不要回头翻原卷对号。</p></div></div>
      <div class="step"><span class="sn">2</span><div><b>限时做，答案涂在题号旁</b><p>遮住旧痕迹，按考场节奏独立完成；选出字母后涂满右上角的 A–E 圆点。</p></div></div>
      <div class="step"><span class="sn">3</span><div><b>过程写在解题区</b><p>每道题下都留好了解题区：列式、画表、排除都在里面完成；题组的两个小题共用一块。</p></div></div>
      <div class="step"><span class="sn">4</span><div><b>隔周遮住再做一遍</b><p>做错的题做个记号，隔周把答案遮住重做；两次都对，才算真正过关。</p></div></div>
    </div>
  </div>

  <div class="anatomy">
    <div class="anat-title">一张题卡上有什么</div>
    <div class="ana-wrap">
      <div class="ana-card">
        <div class="ana-head">
          <div class="ana-id"><span class="ana-n">07</span><span class="ana-u">题</span><span class="pin">1</span></div>
          <div class="ans"><span class="pin">2</span><span class="ans-k">答案</span><span class="bub">A</span><span class="bub">B</span><span class="bub">C</span><span class="bub">D</span><span class="bub">E</span></div>
        </div>
        <div class="ana-stem">题干与五个选项照录原题，不附答案，也不标年份、原题号与考点。</div>
        <div class="ana-work"><span class="work-tag">解题区</span><span class="pin pin3">3</span></div>
      </div>
      <ol class="ana-legend">
        <li><b>①</b><span><em>题号</em>按题型重新连续编号（01–133），不标年份与原题号。</span></li>
        <li><b>②</b><span><em>答案涂点</em>选出字母后涂满对应圆点，批改时一眼可见。</span></li>
        <li><b>③</b><span><em>解题区</em>每道题下留出的一块空白，列式、画表、打草稿都在这里。</span></li>
      </ol>
    </div>
    <p class="ana-note">题组（共用题干的两道小题）排在同一张题卡里：每小题各有答案涂点，题组末尾留一块共用的解题区。</p>
  </div>

  <div class="print-note"><b>关于这一版</b>　这是为黑白打印、双面装订做的版本：全册不靠颜色区分层次，原来的红色强调改为黑色字重与线框，底纹改为留白或浅灰，解题区保持纯白。打印时选 A4、双面（长边翻转）、100% 实际大小，不要选「适合页面」。左右页已按装订镜像排好——订口在内侧 22 mm、外侧 14 mm，页码始终落在外侧；全册 {{{{PTOTAL}}}} 页，是 4 的倍数，可直接骑马钉或胶装。</div>

  <div class="toc-quote">
    <p>错题不是耻辱，是地图。</p>
    <span>—— 把错过的题，再做对一次。</span>
  </div>
</section>'''


def toc_page():
    rows = []
    for sec in SECTIONS:
        a, b = sec["nums"][0], sec["nums"][-1]
        rng = f"{a:02d} — {b:02d}"
        rows.append(f'''
        <tr>
          <td class="c-no">{sec["id"]}</td>
          <td class="c-name">{sec["title"]}<em>{sec["en"]}</em></td>
          <td class="c-range">{rng}</td>
          <td class="c-cnt">{sec["count"]}</td>
          <td class="c-pg">{{{{P{sec["id"]}}}}}</td>
        </tr>''')
    rows.append(f'''
        <tr class="row-appx">
          <td class="c-no">附</td>
          <td class="c-name">来源索引<em>SOURCE INDEX</em></td>
          <td class="c-range">01 — {N_TOTAL:02d}</td>
          <td class="c-cnt">{N_TOTAL}</td>
          <td class="c-pg">{{{{P_APP}}}}</td>
        </tr>''')
    dist_head = "".join(f"<th>{y}</th>" for y in YEARS)
    dist_m, dist_l, dist_t = [], [], []
    for y in YEARS:
        m, l = YEAR_STAT[y]
        dist_m.append(f"<td>{m}</td>")
        dist_l.append(f"<td>{l}</td>")
        dist_t.append(f"<td>{m + l}</td>")
    return f'''
<section class="page toc-page">
  <div class="pt-head"><h1 class="page-title">目录</h1><span class="pt-en">CONTENTS</span></div>
  <p class="lead">按题型分为 9 组，共 {N_TOTAL} 题。同一组内的题目来自五个年份，顺序已打乱；题号是全册连续编号，页码为页脚页码。</p>
  <table class="toc-t">
    <thead>
      <tr><th class="c-no">序号</th><th class="c-name">题型</th><th class="c-range">题号</th><th class="c-cnt">题量</th><th class="c-pg">页码</th></tr>
    </thead>
    <tbody>{''.join(rows)}
    </tbody>
  </table>

  <div class="dist-wrap">
    <div class="dist-title">五个年份，各占多少 <em>BY YEAR</em></div>
    <table class="dist">
      <thead><tr><th class="d-lab">科目</th>{dist_head}<th class="tot">合计</th></tr></thead>
      <tbody>
        <tr><th class="d-lab">数学</th>{''.join(dist_m)}<td class="tot">{N_MATH}</td></tr>
        <tr><th class="d-lab">逻辑</th>{''.join(dist_l)}<td class="tot">{N_LOGIC}</td></tr>
        <tr class="sum"><th class="d-lab">合计</th>{''.join(dist_t)}<td class="tot">{N_TOTAL}</td></tr>
      </tbody>
    </table>
    <p class="dist-note">同一年份的题不会排在一起（相邻两题尽量取自不同年份），避免形成「某年专场」的节奏记忆。</p>
  </div>

  <div class="toc-quote">
    <p>错题不是耻辱，是地图。</p>
    <span>—— 把错过的题，再做对一次。</span>
  </div>
</section>'''


# ---------------------------------------------------------------------------
# 附录：来源索引 + 重做记录
# ---------------------------------------------------------------------------
SHORT_KIND = {"问题求解": "问题求解", "条件充分性判断": "条件判断", "形式逻辑": "形式逻辑", "加强支持": "加强支持",
              "削弱质疑": "削弱质疑", "解释评价": "解释评价", "论证评价": "论证评价", "推论题": "推论题",
              "综合推理": "综合推理", "分析推理": "分析推理"}


def apx_table(items):
    rows = []
    for it in items:
        kind = SHORT_KIND.get(it["kind"], it["kind"])
        fine = it["topic"].replace(" · ", "·").strip()
        for k in (it["kind"], kind):
            if fine.startswith(k + "·"):
                fine = fine[len(k) + 1:]
        label = kind if (not fine or fine == it["kind"] or fine == kind) else f"{kind} · {fine}"
        rows.append(
            f'<tr><td class="a-no">{it["num"]:02d}</td>'
            f'<td class="a-topic">{label}</td>'
            f'<td class="a-src">{it["year"]} · {it["orig"]}</td></tr>')
    return f'''
<table class="apx">
  <thead><tr><th class="a-no">册号</th><th class="a-topic">题型 · 考点</th><th class="a-src">来源</th></tr></thead>
  <tbody>{''.join(rows)}</tbody>
</table>'''


def appendix_pages():
    per_col = 34  # 每栏 34 行，两栏一页
    pages = []
    chunks = [ALL_ITEMS[i:i + per_col * 2] for i in range(0, len(ALL_ITEMS), per_col * 2)]
    for pi, chunk in enumerate(chunks):
        left = chunk[:per_col]
        right = chunk[per_col:]
        title = "来源索引" if pi == 0 else "来源索引（续）"
        lead = ""
        if pi == 0:
            lead = ('<p class="lead">按本册题号排列，共 ' + str(N_TOTAL) + ' 条。需要核对原卷或原错题集时，按「年份 · 原题号」回查；'
                    '题面不标来源，是为了重做时只面对题目本身。</p>')
        mk = '<span class="mk">@@SAPP@@</span>' if pi == 0 else ''
        pages.append(f'''
<section class="section apx-page">
  {mk}
  <div class="pt-head"><h1 class="page-title">{title}</h1><span class="pt-en">SOURCE INDEX</span></div>
  {lead}
  <div class="apx-cols">{apx_table(left)}{apx_table(right)}</div>
</section>''')
    return "\n".join(pages)


# ---------------------------------------------------------------------------
# 组装
# ---------------------------------------------------------------------------
SVG_BW = {
    "#8a5a3b": "#333333", "#b9a68a": "#666666", "#e6edf0": "#d2d2d2", "#f3eee4": "#ffffff",
    "#f7f1e4": "#e3e3e3", "#cfcfcf": "#d0d0d0", "#e6e6e6": "#eaeaea", "#9a9a9a": "#8a8a8a",
    "#222": "#111111", "#555": "#444444",
}


def bw_svg(html):
    """题图里的棕/蓝/米色在黑白打印下会发灰发虚，统一换成黑线 + 可见的浅灰填充。"""
    def repl(m):
        s = m.group(0)
        for k, v in SVG_BW.items():
            s = s.replace(k, v)
        return s.replace('fill-opacity="0.38"', 'fill-opacity="0.55"')
    return re.sub(r"<svg.*?</svg>", repl, html, flags=re.S)


def build_html():
    secs = []
    for sec in SECTIONS:
        cards = []
        for u in sec["order"]:
            cards.append(card_group(u, sec) if u["mode"] == "group" else card_single(u, sec))
        rule = RULE_BOX if sec.get("rule") else ""
        secs.append(f'''
<section class="section sec-{sec["id"]}">
  <span class="mk">@@S{sec["id"]}@@</span>
  {sec_head(sec)}
  {rule}
  {"".join(cards)}
</section>''')
    appx = appendix_pages()
    html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>管综错题集 · 做题版（五卷合订）</title>
<style>{CSS}</style>
</head>
<body>
{COVER}
{HOWTO}
{toc_page()}
{"".join(secs)}
{appx}
</body>
</html>'''
    return bw_svg(html)


def fill_pages(html, pages):
    for k, v in pages.items():
        html = html.replace("{{" + k + "}}", str(v))
    return html


# ---------------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------------
CSS = r'''
@font-face{font-family:'NSerif';src:url('file:///C:/Windows/Fonts/NotoSerifSC-VF.ttf');font-weight:200 900;font-style:normal;}
@font-face{font-family:'NSans';src:url('file:///C:/Windows/Fonts/NotoSansSC-VF.ttf');font-weight:100 900;font-style:normal;}

:root{
  --ink:#111; --ink2:#2b2b2b; --muted:#555; --faint:#777;
  --red:#111; --red-deep:#111; --red-soft:#e8e8e8;
  --paper:#fff; --card:#fff; --line:#6f6f6f; --line2:#c9c9c9; --tint:#fff; --work:#fff;
  --serif:'NSerif','STSong','SimSun',serif;
  --sans:'NSans','Microsoft YaHei','SimHei',sans-serif;
  --num:Georgia,'Times New Roman',serif;
  --math:'Cambria Math','Cambria','Times New Roman',serif;
}
*{box-sizing:border-box; -webkit-print-color-adjust:exact; print-color-adjust:exact;}
html,body{margin:0;padding:0;}
body{font-family:var(--serif); color:var(--ink); font-size:10.3pt; line-height:1.72; background:#fff;}
i{font-family:var(--math); font-style:italic; padding:0 .04em;}
sup{font-size:.68em; line-height:0; vertical-align:super; font-family:var(--math); font-style:normal;}
sub{font-size:.68em; line-height:0; vertical-align:sub; font-family:var(--math); font-style:normal;}
b{font-weight:700;}
p{margin:0;}

.frac{display:inline-flex; flex-direction:column; vertical-align:middle; text-align:center;
      font-size:.78em; line-height:.98; margin:0 .16em; font-family:var(--math); font-style:normal; position:relative; top:-.12em;}
.frac i{font-style:normal; padding:0 .3em;}
.frac i:first-child{border-bottom:.55pt solid currentColor; padding-bottom:.06em;}

/* ---------------- 页面与装订边（镜像页边距） ---------------- */
@page{size:A4; margin:12mm 14mm 15mm 14mm;}
@page :left{margin-left:14mm; margin-right:22mm;}
@page :right{margin-left:22mm; margin-right:14mm;}
@page cover{size:A4; margin:0;}

/* ---------------- 封面 ---------------- */
.cover{page:cover; width:210mm; height:296.8mm; padding:15mm 16mm 14mm; background:#fff; display:flex; break-after:page; overflow:hidden;}
.cv-frame{flex:1; position:relative; border:1.1pt solid var(--ink); padding:12mm 13mm 10mm; display:flex; flex-direction:column; justify-content:space-between;}
.cv-frame::after{content:""; position:absolute; left:1.9mm; top:1.9mm; right:1.9mm; bottom:1.9mm; border:.45pt solid var(--ink); pointer-events:none;}
.cv-top{display:flex; justify-content:space-between; align-items:center; font-family:var(--sans);
  font-size:8.2pt; letter-spacing:.16em; color:var(--ink2); padding-bottom:4mm; border-bottom:.6pt solid #777;}
.cv-top-r{color:var(--muted);}
.cv-mid{padding-top:2mm;}
.cv-year{font-family:var(--num); font-size:150pt; line-height:.84; letter-spacing:-.03em; color:var(--ink);
  margin-left:-2.5mm; font-weight:400;}
.cv-year small{font-family:var(--serif); font-size:23pt; font-weight:700; letter-spacing:.06em; color:var(--ink2);
  margin-left:5mm;}
.cv-title-row{display:flex; align-items:flex-end; justify-content:space-between; margin-top:5mm;}
.cv-title{font-family:var(--serif); font-weight:700; font-size:52pt; letter-spacing:.24em; line-height:1.1;
  margin:0; color:var(--ink);}
.cv-stamp{width:23mm; height:31mm; border:1.5pt solid var(--ink); color:var(--ink); display:flex; flex-direction:column;
  align-items:center; justify-content:center; font-family:var(--serif); font-weight:700; font-size:17pt;
  line-height:1.18; transform:rotate(-4deg); margin-right:3mm; margin-bottom:2mm; letter-spacing:0;
  box-shadow:inset 0 0 0 .8pt #fff, inset 0 0 0 1.3pt var(--ink);}
.cv-stamp span{display:block;}
.cv-sub{margin-top:11mm; font-family:var(--sans); font-size:12.5pt; letter-spacing:.2em; color:var(--ink2); font-weight:500;}
.cv-sub2{margin-top:3.6mm; font-family:var(--sans); font-size:8.8pt; letter-spacing:.26em; color:var(--muted);}
.cv-sub2::before{content:""; display:inline-block; width:12mm; height:.8pt; background:var(--ink); vertical-align:middle; margin-right:4mm;}
.cv-bottom{border-top:.6pt solid #777; padding-top:5mm;}
.cv-stats{display:flex; align-items:flex-end;}
.cv-stat{padding-right:11mm; margin-right:11mm; border-right:.6pt solid #999;}
.cv-stat b{display:block; font-family:var(--num); font-size:30pt; font-weight:400; line-height:1; color:var(--ink);}
.cv-stat span{display:block; font-family:var(--sans); font-size:8.6pt; letter-spacing:.24em; color:var(--muted); margin-top:2.4mm;}
.cv-stat-total{border-right:none; padding-right:0; margin-right:11mm;}
.cv-stat-total b{color:var(--ink);}
.cv-mix{font-family:var(--sans); font-size:7.6pt; line-height:1.85; color:var(--muted); letter-spacing:.02em; padding-bottom:1mm;}
.cv-meta{display:flex; flex-direction:column; gap:1.5mm; font-family:var(--sans); font-size:7.4pt; color:var(--muted);
  letter-spacing:.04em; margin-top:7mm;}

/* ---------------- 通用页面 ---------------- */
.page{padding-top:2mm;}
.pt-head{display:flex; align-items:baseline; justify-content:space-between; border-bottom:1.6pt solid var(--ink);
  padding-bottom:3.2mm; margin-bottom:6mm;}
.page-title{font-family:var(--serif); font-weight:700; font-size:26pt; letter-spacing:.2em; margin:0; line-height:1.2;}
.pt-en{font-family:var(--sans); font-size:8pt; letter-spacing:.34em; color:var(--muted);}
.lead{font-size:9.8pt; color:var(--ink2); margin-bottom:5mm; text-align:justify; line-height:1.78;}
.lead b{color:var(--ink);}

/* ---------------- 使用说明 ---------------- */
.howto-page{break-after:page;}
.howto{background:#fff; border:1pt solid #444; padding:6.8mm 8mm 6mm;}
.howto-title{font-size:11pt; font-weight:700; letter-spacing:.14em; margin-bottom:4.8mm;}
.howto-grid{display:grid; grid-template-columns:1fr 1fr; gap:5mm 9mm;}
.step{display:flex; gap:3mm;}
.step .sn{font-family:var(--num); font-size:11pt; font-weight:700; color:var(--ink); border:.9pt solid var(--ink); width:6.4mm; height:6.4mm;
  border-radius:50%; display:inline-flex; align-items:center; justify-content:center; flex:none; margin-top:.8mm; line-height:1;}
.step b{font-family:var(--sans); font-size:9.2pt; letter-spacing:.04em; display:block; margin-bottom:.8mm;}
.step p{font-size:8.5pt; line-height:1.7; color:var(--ink2); text-align:justify;}

.anatomy{margin-top:9mm;}
.anat-title{font-size:11pt; font-weight:700; letter-spacing:.14em; margin-bottom:4.4mm;}
.ana-wrap{display:flex; gap:10mm; align-items:center;}
.ana-card{width:103mm; flex:none; position:relative; border:.8pt solid #777; background:#fff; padding:3.4mm 4.6mm 3mm; margin-left:2mm;}
.ana-head{display:flex; align-items:center; justify-content:space-between; padding-bottom:1.8mm; margin-bottom:2mm; border-bottom:.6pt solid #c9c9c9;}
.ana-id{display:flex; align-items:center;}
.ana-n{font-family:var(--num); font-size:19pt; font-weight:700; color:var(--ink); line-height:1;}
.ana-u{font-family:var(--sans); font-size:7.2pt; color:var(--muted); margin-left:1.4mm; letter-spacing:.12em;}
.ana-card .bub{width:6mm; height:6mm; font-size:7.4pt;}
.ana-card .ans{gap:1.2mm;}
.ana-stem{font-size:8.8pt; color:var(--ink2); line-height:1.65; text-align:justify;}
.ana-work{position:relative; height:26mm; margin-top:2.2mm; border:.8pt dashed #777; border-radius:1.4mm; background-color:#fff;}
.pin{display:inline-flex; width:4.5mm; height:4.5mm; border-radius:50%; background:var(--ink); color:#fff; font-family:var(--num);
  font-size:7.4pt; font-weight:700; align-items:center; justify-content:center; line-height:1; flex:none; letter-spacing:0;}
.ana-id .pin{margin-left:2mm;}
.ana-work .pin{position:absolute; right:2.4mm; top:2mm;}
.ana-legend{list-style:none; margin:0; padding:0; flex:1;}
.ana-legend li{display:flex; gap:2.4mm; align-items:flex-start; padding:2.6mm 0; border-bottom:.5pt dotted #999; font-size:8.4pt; line-height:1.62; color:var(--ink2);}
.ana-legend li:last-child{border-bottom:none;}
.ana-legend li b{flex:none; color:var(--ink); font-family:var(--sans); font-weight:700; font-size:9pt; line-height:1.5;}
.ana-legend em{font-style:normal; font-family:var(--sans); font-weight:700; color:var(--ink); margin-right:1.6mm;}
.ana-note{margin-top:3mm; font-family:var(--sans); font-size:7.8pt; color:var(--muted); line-height:1.7; text-align:justify;}

.toc-quote{margin-top:9mm; text-align:center; color:var(--ink2);}
.toc-quote p{font-size:14pt; letter-spacing:.24em; font-weight:700;}
.toc-quote span{display:block; margin-top:2.2mm; font-family:var(--sans); font-size:8.2pt; letter-spacing:.14em; color:var(--muted);}

.print-note{margin-top:7mm; border-top:.5pt solid #c9c9c9; padding-top:2.8mm; font-family:var(--sans); font-size:7.4pt;
  color:var(--muted); line-height:1.75; letter-spacing:.02em; text-align:justify;}
.print-note b{color:var(--ink2); font-weight:600;}

/* ---------------- 目录 ---------------- */
.toc-page{break-after:page;}
.toc-page .pt-head{margin-bottom:5mm;}
.toc-page .lead{margin-bottom:4mm;}
table.toc-t{width:100%; border-collapse:collapse;}
table.toc-t th{font-family:var(--sans); font-weight:500; font-size:7.4pt; letter-spacing:.1em; color:#444;
  text-align:left; padding:0 1.6mm 1.8mm; border-bottom:1.2pt solid var(--ink); white-space:nowrap;}
table.toc-t td{padding:2.44mm 1.6mm; border-bottom:.5pt solid var(--line2); vertical-align:middle;}
.c-no{width:15mm; font-family:var(--num); font-size:12.5pt; font-weight:700; color:var(--ink);}
.c-name{font-size:11pt; font-weight:700; letter-spacing:.04em; line-height:1.22;}
.c-name em{display:block; font-style:normal; font-family:var(--sans); font-weight:400; font-size:6.2pt; letter-spacing:.14em; color:#666; margin-top:.6mm;}
.c-range{font-family:var(--num); font-size:9.2pt; color:var(--ink2); white-space:nowrap; width:34mm;}
.c-cnt{font-family:var(--num); font-size:11.5pt; width:24mm; text-align:right; padding-right:12mm !important;}
.c-pg{font-family:var(--num); font-size:11.5pt; width:24mm; text-align:center;}
tr.row-appx td{background:#ececec !important; border-top:.8pt solid #777;}
tr.row-appx .c-name{font-size:10.4pt;}

.dist-wrap{margin-top:7.4mm; border:.8pt solid #777; background:#fff; padding:4.4mm 6mm 3.8mm;}
.dist-title{font-size:10pt; font-weight:700; letter-spacing:.1em; margin-bottom:2.4mm;}
.dist-title em{font-style:normal; font-family:var(--sans); font-size:7pt; font-weight:400; letter-spacing:.24em; color:#666; margin-left:2.4mm;}
table.dist{width:100%; border-collapse:collapse; font-family:var(--num); font-size:10pt; text-align:center;}
table.dist thead th{font-family:var(--sans); font-weight:500; font-size:8pt; color:#444; padding:1.2mm 1mm; border-bottom:1pt solid var(--ink); letter-spacing:.06em;}
table.dist td{padding:1.5mm 1mm; border-bottom:.5pt solid var(--line2);}
table.dist tbody th{font-family:var(--sans); font-weight:500; font-size:8.4pt; color:var(--ink2);}
table.dist .d-lab{text-align:left; padding-left:1.6mm;}
table.dist .tot{color:var(--ink); font-weight:700; background:#ebebeb;}
table.dist tr.sum td, table.dist tr.sum th{font-weight:700; color:var(--ink); border-bottom:none;}
table.dist tr.sum .tot{font-size:11.5pt;}
.dist-note{font-family:var(--sans); font-size:7.4pt; color:var(--muted); margin-top:2.4mm; line-height:1.6;}

/* ---------------- 章节头 ---------------- */
.section{break-before:page; position:relative;}
.mk{position:absolute; left:0; top:0; font-size:2pt; color:#ffffff; letter-spacing:0; line-height:1;}
.sec-head{display:flex; align-items:flex-start; border-bottom:1.6pt solid var(--ink); padding-bottom:3.2mm; margin-bottom:4mm;}
.sec-index{font-family:var(--num); font-size:42pt; line-height:.9; color:var(--ink); width:25mm; flex:none; letter-spacing:-.02em; font-weight:700;}
.sec-main{flex:1; padding-top:1mm;}
.sec-kicker{font-family:var(--sans); font-size:7.2pt; letter-spacing:.3em; color:var(--muted); margin-bottom:2mm;}
.sec-main h2{font-size:21pt; font-weight:700; letter-spacing:.1em; margin:0 0 2mm; line-height:1.2;}
.sec-main p{font-size:8.6pt; color:var(--ink2); line-height:1.62; max-width:124mm; text-align:justify;}
.sec-count{flex:none; text-align:right; padding-top:2.6mm;}
.sec-count b{font-family:var(--num); font-size:28pt; font-weight:400; line-height:1; color:var(--ink);}
.sec-count span{font-family:var(--sans); font-size:8pt; color:var(--muted); margin-left:1.4mm;}
.sec-count em{display:block; font-style:normal; font-family:var(--num); font-size:8pt; color:var(--faint); letter-spacing:.08em; margin-top:1.4mm;}

/* ---------------- 统一选项 ---------------- */
.rule-box{border:.8pt solid #555; background:#fff; padding:2.8mm 5.5mm 2.4mm; margin-bottom:3.6mm; break-inside:avoid;}
.rb-title{font-family:var(--sans); font-size:8.2pt; font-weight:600; letter-spacing:.14em; margin-bottom:1.6mm; color:var(--ink2);}
.rb-list{display:grid; grid-template-columns:1fr 1fr; gap:1mm 6mm;}
.rb-list div{display:flex; align-items:baseline; font-size:8.8pt; line-height:1.55;}
.rb-list b{font-family:var(--num); font-weight:700; color:var(--ink); width:5mm; flex:none;}

/* ---------------- 题卡 ---------------- */
.q{break-inside:avoid; border:.7pt solid #777; background:#fff; padding:3.2mm 6mm 2.8mm; margin-bottom:3.2mm;}
.q-head{display:flex; align-items:center; justify-content:space-between; padding-bottom:1.5mm; margin-bottom:1.9mm; border-bottom:.6pt solid #bbb;}
.q-id{display:flex; align-items:baseline;}
.q-id .n{font-family:var(--num); font-size:20pt; font-weight:700; color:var(--ink); line-height:1; letter-spacing:.01em;}
.q-id .n-range{font-size:17pt; letter-spacing:.02em;}
.q-id .u{font-family:var(--sans); font-size:7.6pt; color:var(--muted); margin-left:1.6mm; letter-spacing:.14em;}
.grp-note{font-family:var(--sans); font-size:7.4pt; color:var(--muted); letter-spacing:.06em;}

.ans{display:flex; align-items:center; gap:1.5mm; flex:none;}
.ans-k{font-family:var(--sans); font-size:7.2pt; letter-spacing:.12em; color:#444; margin-right:.8mm;}
.bub{width:7mm; height:7mm; border:.9pt solid #333; border-radius:50%; display:inline-flex; align-items:center; justify-content:center;
  font-family:var(--num); font-size:8.4pt; font-weight:700; color:var(--ink); line-height:1; background:#fff;}

.q-content{overflow:hidden;}
.body{overflow:hidden;}
.fig{float:right; margin:.6mm 0 2mm 6mm; text-align:center;}
.svg-fig{width:100%; height:auto; display:block;}
.svg-t{font-family:var(--serif); font-size:12px; fill:#111;}
.svg-s{font-family:var(--sans); font-size:9px; fill:#111;}
.stem{text-align:justify; line-height:1.68;}
.stem p.stem{margin:0;}
.stem p.stem + p.stem{margin-top:1.4mm;}
.stem .sp{margin-bottom:1.2mm; text-align:justify;}
.stem .sp:last-child{margin-bottom:0;}
.ask{margin-top:.9mm; font-weight:700; line-height:1.62;}
.conds{margin-top:1.8mm; background:#fff; border:.5pt solid #bbb; border-left:2.4pt solid var(--ink); padding:1.7mm 4mm 1.5mm 3mm; font-size:10pt; line-height:1.62;}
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

/* ---------------- 表格题 ---------------- */
.dtbl{width:100%; border-collapse:collapse; margin:2.2mm 0 1.8mm; font-size:9.4pt; line-height:1.5;}
.dtbl th,.dtbl td{border:.6pt solid #777; padding:1.2mm 2mm; text-align:center;}
.dtbl th{font-family:var(--sans); font-weight:600; background:#e8e8e8; font-size:8.8pt; letter-spacing:.04em; color:var(--ink);}
.dtbl td:first-child{font-family:var(--sans); font-size:8.8pt; background:#f2f2f2;}
.dtbl td{font-family:var(--num);}
.dtbl-q54 td:last-child{font-family:var(--sans); font-size:8.8pt;}

.tbl{border-collapse:collapse; font-size:9pt; line-height:1.35;}
.tbl th, .tbl td{border:.6pt solid #777; text-align:center; padding:.9mm 1.6mm;}
.tbl thead th{font-family:var(--sans); font-weight:600; font-size:8pt; background:#e8e8e8; color:var(--ink);}
.tbl .tl{text-align:left; padding-left:2.2mm;}
.tbl-44{width:100%; margin:1.8mm 0 1.6mm;}
.tbl-44 td, .tbl-44 th{padding:1.1mm 1.4mm;}
.tbl-44 .tc{width:24mm;}
.tbl-49{float:right; margin:0 0 2mm 6mm; width:48mm;}
.tbl-49 td{width:9mm; height:9mm; padding:0; font-size:11pt; vertical-align:middle;}
.tbl-49 .circ{font-family:var(--num); font-size:10pt;}
.tbl-54{width:100%; margin:1.8mm 0 1.6mm; font-size:8.4pt;}
.tbl-54 thead th{padding:1.1mm .6mm;}
.tbl-54 .th-row{width:20mm; background:#e8e8e8; font-weight:400; text-align:center; padding:.8mm .4mm;}
.tbl-54 .th-row b{display:block; font-family:var(--sans); font-size:8pt; font-weight:600;}
.tbl-54 .th-row em{display:block; font-family:var(--num); font-style:normal; font-size:6.6pt; color:var(--muted);}
.tbl-54 td{padding:1.2mm .8mm; line-height:1.35;}
.tbl-54 td small{display:block; font-size:7pt; color:var(--ink2);}
.tbl-54 td.off{background:#c9c9c9; color:var(--ink); font-weight:600;}
.tbl-54 .corner{position:relative; width:20mm; height:11mm; background:#e8e8e8;}
.tbl-54 .corner span{position:absolute; font-size:7pt; font-weight:400; color:var(--ink2);}
.tbl-54 .corner span:first-child{left:1.4mm; bottom:1mm;}
.tbl-54 .corner span:last-child{right:1.4mm; top:1mm;}

/* ---------------- 解题区 ---------------- */
.work{position:relative; margin-top:2.4mm; border:.8pt dashed #808080; border-radius:1.4mm; background-color:#fff; break-inside:avoid;}
.work-tag{position:absolute; left:2.6mm; top:1.5mm; font-family:var(--sans); font-size:7pt; letter-spacing:.14em; color:#8c8c8c; line-height:1.5;}

/* ---------------- 题组 ---------------- */
.q-group .shared{background:#fff; border:.5pt solid #bbb; border-left:2.4pt solid var(--ink); padding:2.3mm 4mm 2mm; margin-bottom:2.6mm;}
.shared-tag{font-family:var(--sans); font-size:7.2pt; font-weight:700; letter-spacing:.16em; color:var(--ink); margin-bottom:1.4mm;}
.shared .sp{margin-bottom:.8mm; font-size:10pt; line-height:1.62; text-align:justify;}
.shared .sp:last-child{margin-bottom:0;}
.shared .tbl{margin-top:1.6mm; margin-bottom:1.2mm;}
.sub{border-top:.6pt solid #bbb; padding-top:2.2mm;}
.sub + .sub{margin-top:2.4mm;}
.sub-head{display:flex; align-items:center; justify-content:space-between; gap:5mm;}
.sub-id{display:flex; align-items:baseline; flex:1;}
.sub-no{font-family:var(--num); font-size:14pt; font-weight:700; color:var(--ink); line-height:1; flex:none; margin-right:1.8mm;}
.sub-ask{font-weight:700; text-align:justify; line-height:1.6;}
.sub .opts{margin-top:1.4mm;}

/* ---------------- 附录 ---------------- */
.apx-page .lead{margin-bottom:4.4mm;}
.apx-cols{display:flex; gap:6mm; align-items:flex-start;}
table.apx{width:83mm; border-collapse:collapse; table-layout:fixed;}
table.apx th{font-family:var(--sans); font-weight:600; font-size:6.8pt; letter-spacing:.06em; color:#444;
  text-align:left; padding:0 .8mm 1.4mm; border-bottom:1pt solid var(--ink); white-space:nowrap;}
table.apx td{padding:0 .8mm; height:6.2mm; border-bottom:.5pt solid var(--line2); font-size:7.4pt; line-height:1.2; vertical-align:middle;}
table.apx .a-no{width:8.5mm; font-family:var(--num); font-size:8pt; color:var(--ink); font-weight:700;}
table.apx .a-topic{width:53mm; font-family:var(--sans); font-size:7.1pt; color:var(--ink2); letter-spacing:.01em; white-space:nowrap; overflow:hidden;}
table.apx .a-src{width:21.5mm; font-family:var(--num); font-size:7.2pt; color:var(--ink); white-space:nowrap;}
'''


# ---------------------------------------------------------------------------
# 渲染
# ---------------------------------------------------------------------------
def render(html_path, pdf_path, check=False):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(**chromium_kwargs())
        page = browser.new_page(viewport={"width": 680, "height": 1000})
        page.goto("file:///" + html_path.replace("\\", "/"))
        page.emulate_media(media="print")
        page.wait_for_timeout(1500)
        report = None
        if check:
            report = page.evaluate("""() => {
              const mm = 96/25.4;
              const qs = [...document.querySelectorAll('.q')];
              const hs = qs.map(q => ({no: q.dataset.no, h: q.getBoundingClientRect().height / mm}));
              hs.sort((a,b) => b.h - a.h);
              const over = [];
              for (const q of qs) {
                const qr = q.getBoundingClientRect();
                for (const el of q.querySelectorAll('*')) {
                  const r = el.getBoundingClientRect();
                  if (r.width === 0 || r.height === 0) continue;
                  if (r.right > qr.right - 1 || r.left < qr.left - 3) {
                    over.push({no: q.dataset.no, tag: el.tagName + '.' + (el.className || ''), right: Math.round(r.right - qr.right), left: Math.round(r.left - qr.left)});
                    break;
                  }
                }
              }
              const se = [...document.querySelectorAll('.section, .howto-page, .toc-page, .cover')].map(s => ({cls: s.className, h: s.getBoundingClientRect().height / mm}));
              const de = document.documentElement;
              return {top: hs.slice(0, 6), over: over.slice(0, 20), se, sw: de.scrollWidth / mm};
            }""")
        page.pdf(path=pdf_path, prefer_css_page_size=True, print_background=True)
        browser.close()
    return report


def find_pages(pdf_path):
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(pdf_path)
    found = {}
    for i in range(len(doc)):
        try:
            txt = doc[i].get_textpage().get_text_range()
        except Exception:
            txt = ""
        flat = re.sub(r"\s+", "", txt)
        for m in re.findall(r"@@S(\d\d|APP)@@", flat):
            key = ("P" + m) if m.isdigit() else "P_APP"
            if key not in found:
                found[key] = i + 1
    return found, len(doc)


# ---------------------------------------------------------------------------
# 页脚（外侧页码 + 内侧书名）与定稿
# ---------------------------------------------------------------------------
RUN_TITLE = "管综错题集 · 做题版（五卷合订）"
RUN_FONT = os.path.join(WORK, "_runfont.ttf")
INNER_MM, OUTER_MM = 22.0, 14.0


def make_run_font():
    """只保留页脚用到的十几个字，嵌进 PDF 不占体积。"""
    from fontTools import subset
    opts = subset.Options()
    opts.layout_features = []
    opts.hinting = False
    opts.desubroutinize = True
    opts.drop_tables += ["DSIG"]
    f = subset.load_font(RUN_FONT_SRC, opts)
    ss = subset.Subsetter(options=opts)
    ss.populate(text=RUN_TITLE + "0123456789")
    ss.subset(f)
    subset.save_font(f, RUN_FONT, opts)


def finalize(pages, n_pages, total):
    import pymupdf as fitz
    if not os.path.exists(RUN_FONT):
        make_run_font()
    doc = fitz.open(OUT_PDF)
    assert len(doc) == n_pages, (len(doc), n_pages)
    W, H = doc[0].rect.width, doc[0].rect.height
    pad = total - n_pages
    for _ in range(pad):                       # 末尾补白页，凑成 4 的倍数
        doc.new_page(width=W, height=H)

    MM = 72 / 25.4
    inner, outer = INNER_MM * MM, OUTER_MM * MM
    f_run = fitz.Font(fontfile=RUN_FONT)
    run_w = f_run.text_length(RUN_TITLE, fontsize=7)
    ink = (0.07, 0.07, 0.07)
    soft = (0.27, 0.27, 0.27)
    for i in range(1, n_pages):                # 封面（第 1 页）与末尾补白页不排页脚
        page = doc[i]
        n = i + 1
        y = H - 9.2 * MM
        page.insert_font(fontname="runfont", fontfile=RUN_FONT)
        num = str(n)
        num_w = fitz.get_text_length(num, fontname="tiro", fontsize=9)
        if n % 2 == 1:                         # 右页：订口在左，页码在外侧（右）
            page.insert_text((inner, y), RUN_TITLE, fontname="runfont", fontsize=7, color=soft)
            page.insert_text((W - outer - num_w, y), num, fontname="tiro", fontsize=9, color=ink)
        else:                                  # 左页：订口在右，页码在外侧（左）
            page.insert_text((outer, y), num, fontname="tiro", fontsize=9, color=ink)
            page.insert_text((W - inner - run_w, y), RUN_TITLE, fontname="runfont", fontsize=7, color=soft)

    toc = [[1, "封面", 1], [1, "使用说明", 2], [1, "目录", 3]]
    for key, title in [
        ("P01", "01  数学 · 问题求解"),
        ("P02", "02  数学 · 条件充分性判断"),
        ("P03", "03  逻辑 · 形式逻辑"),
        ("P04", "04  逻辑 · 加强支持"),
        ("P05", "05  逻辑 · 削弱质疑"),
        ("P06", "06  逻辑 · 解释与论证评价"),
        ("P07", "07  逻辑 · 推论题"),
        ("P08", "08  逻辑 · 综合推理"),
        ("P09", "09  逻辑 · 分析推理"),
        ("P_APP", "附  来源索引"),
    ]:
        toc.append([1, title, pages[key]])
    doc.set_toc(toc)
    doc.set_metadata({
        "title": "管综错题集 · 做题版（五卷合订）· 黑白打印成册版",
        "author": "整理：小九",
        "subject": "2017 / 2020 / 2023 / 2024 / 2025 五份管综错题集合并 · 同型归并 · 组内乱序 · 黑白打印装订版（A4 双面，内侧装订留白 22 mm）",
        "keywords": "管理类联考, 199, 管综, 错题集, 做题版, 黑白打印, 装订, 数学, 逻辑",
        "creator": "WorkBuddy",
        "producer": "Chromium / PyMuPDF",
    })
    tmp = os.path.join(WORK, "_final.pdf")
    doc.save(tmp, garbage=3, deflate=True)
    doc.close()
    with open(tmp, "rb") as fi, open(OUT_PDF, "wb") as fo:   # 直接写回，避免 Windows 下 rename 被占用
        fo.write(fi.read())
    os.remove(tmp)
    print("final:", OUT_PDF)
    print("  pages:", total, "(layout %d + pad %d)" % (n_pages, pad), "size:", os.path.getsize(OUT_PDF))


def main():
    html = build_html()
    blanks = {k: "00" for k in ["P_APP", "PTOTAL"] + ["P" + s["id"] for s in SECTIONS]}
    html1 = fill_pages(html, blanks)
    open(OUT_HTML, "w", encoding="utf-8").write(fix_fonts(html1))
    rep = render(OUT_HTML, TMP_PDF, check=True)
    pages, n_pages = find_pages(TMP_PDF)
    print("pass1 pages:", n_pages, "found:", pages)
    if rep:
        print("page width used (mm):", round(rep["sw"], 1))
        print("tallest cards (mm):", [(r["no"], round(r["h"], 1)) for r in rep["top"]])
        print("overflow:", rep["over"])
        print("blocks:", [(r["cls"], round(r["h"], 1)) for r in rep["se"]])
    total = n_pages + (-n_pages) % 4
    html2 = fill_pages(html, pages).replace("{{PTOTAL}}", str(total))
    open(OUT_HTML, "w", encoding="utf-8").write(fix_fonts(html2))
    render(OUT_HTML, OUT_PDF, check=False)
    pages2, n_pages2 = find_pages(OUT_PDF)
    print("final pages:", n_pages2, "found:", pages2, "target total:", total)
    assert n_pages2 == n_pages, (n_pages2, n_pages)
    finalize(pages2, n_pages2, total)
    json.dump(dict(pages=pages2, n_pages=n_pages2, total=total, n_total=N_TOTAL),
              open(os.path.join(WORK, "_meta.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
