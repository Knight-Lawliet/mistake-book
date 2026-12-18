# -*- coding: utf-8 -*-
"""《管综错题集·做题版（五卷合订）》答案册 —— 详解 + 通法
读取 parts/p01..p06.json，合成 HTML 并用 Playwright Chromium 打印 A4 PDF。
"""
import os, sys, json, re, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
_TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools")
sys.path.insert(0, _TOOLS)
from paths import ANSWERS, INDEX, DIST, fix_fonts, out_dir, chromium_kwargs

WORK = out_dir("answer_key")
OUT_PDF = os.environ.get("KEY_OUT") or os.path.join(DIST, "管综错题集·做题版（五卷合订）·答案册.pdf")
OUT_HTML = os.path.join(WORK, "答案册.html")

SECTIONS = [
    ("01", "数学 · 问题求解", "MATHEMATICS · PROBLEM SOLVING", 1, 32,
     "五选一，重“模型识别 + 精确计算”。先判断考点（应用题、几何、排列组合、概率、数列、代数最值），再选对应模型列式；能特值、能画图的先画先代，最后用估算或选项量级兜底。"),
    ("02", "数学 · 条件充分性判断", "MATHEMATICS · DATA SUFFICIENCY", 33, 62,
     "只判断“条件能否推出结论”，不必求出具体值。固定流程：先单独验证（1），再单独验证（2），都不行再联合；证不充分优先举反例，证充分用等价变形、判别式、韦达、单调性。"),
    ("03", "形式逻辑", "LOGIC · FORMAL REASONING", 63, 64,
     "先把自然语言翻译成逻辑式：只有…才（后推前）、如果…则（前推后），再逆否、串联、归谬。正确答案几乎都由“逆否等价 + 存在量词”得到。"),
    ("04", "加强支持", "LOGIC · STRENGTHEN", 65, 80,
     "先圈论据与结论，再看缺口：缺联系就搭桥，讲机制就补原理，讲措施就证可行/有效。选非题（除哪项外）先判方向，无关项与反向项直接出局；个案、类比、背景通常力度弱。"),
    ("05", "削弱质疑", "LOGIC · WEAKEN", 81, 87,
     "锁定结论再找攻击点：切断论据与结论的联系、因果倒置、另有他因、否定措施可行性、指出样本/数据不能说明结论。选非题同样先看“方向对不对”。"),
    ("06", "解释与论证评价", "LOGIC · EXPLANATION & EVALUATION", 88, 91,
     "解释题要同时容下矛盾双方，优先找能说明“差异从何而来”的选项；论证评价（分歧点）先分别提炼双方主张，再找针锋相对的焦点，不被偷换概念的选项带偏。"),
    ("07", "推论题", "LOGIC · INFERENCE", 92, 98,
     "只认“从题干必然推出”。排除法为主：过度推断、偷换概念、无据比较、绝对化（所有/从不/一定）优先划掉；数量题用比例与集合关系算，语义题回到原文逐句对照。"),
    ("08", "综合推理", "LOGIC · COMPOSITE REASONING", 99, 113,
     "条件多、信息碎：先形式化（→、∧、∨、¬）再归谬/逆否；一一对应画表，排序画轴，选人画格子。常用两招：假设法与代入排除。"),
    ("09", "分析推理", "LOGIC · ANALYTICAL REASONING", 114, 133,
     "大表题与排序题为主：列表（人×物/人×时间）、描点、从确定信息入手；遇到“至多/至少”“不可能”先想计数与抽屉；条件不确定时穷举关键分支，再用选项逐一验证。"),
]

# 短答案内容（用于解析前的“答案”提示，与 parts 中的 why 互相印证）
def load_items():
    meta = json.load(open(os.path.join(INDEX, "items.json"), encoding="utf-8"))
    m = {}
    for it in meta:
        for idx in range(it["a"], it["b"] + 1):
            m[idx] = it
    return m


def load_parts():
    data = {}
    for i in range(1, 7):
        p = os.path.join(ANSWERS, f"p0{i}.json")
        d = json.load(open(p, encoding="utf-8"))
        for k, v in d.items():
            data[int(k)] = v
    return data



TAG_RE = re.compile(r'</?(?:p|b|br|ul|ol|li|div|span|i|em|strong|sup|sub)(?:\s+[^<>]*?)?/?>')

def fix_html(s):
    """Escape stray '<' '>' in text segments while keeping allowed tags."""
    if not s:
        return ""
    out, last = [], 0
    for m in TAG_RE.finditer(s):
        seg = s[last:m.start()]
        seg = re.sub(r'&(?!lt;|gt;|amp;|nbsp;|quot;|#\d+;)', '&amp;', seg)
        seg = seg.replace('<', '&lt;').replace('>', '&gt;')
        out.append(seg); out.append(m.group(0)); last = m.end()
    seg = s[last:]
    seg = re.sub(r'&(?!lt;|gt;|amp;|nbsp;|quot;|#\d+;)', '&amp;', seg)
    seg = seg.replace('<', '&lt;').replace('>', '&gt;')
    out.append(seg)
    return ''.join(out)

SUB_RE1 = re.compile(r'([A-Za-z])_\{([^{}<>]*)\}')
SUB_RE2 = re.compile(r'([A-Za-z])_([A-Za-z0-9])')

def pretty_math(s):
    """把 a_n / a_{n+2} 这类下划线下标排成真正的下标 <sub>，方便阅读。"""
    if not s:
        return s
    s = SUB_RE1.sub(r'\1<sub>\2</sub>', s)
    s = SUB_RE2.sub(r'\1<sub>\2</sub>', s)
    return s

def esc(s):
    return s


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
body{font-family:var(--serif); color:var(--ink); font-size:10pt; line-height:1.72; background:#fff;}
b{font-weight:700;}
p{margin:0;}
i{font-family:var(--math); font-style:italic;}
sup{font-size:.68em; line-height:0; vertical-align:super;}
sub{font-size:.68em; line-height:0; vertical-align:sub;}
.sec{{}}

/* ---------- 封面 ---------- */
.cover{position:relative; height:262mm; padding:14mm 14mm 11mm; background:var(--paper);
  border:1px solid #d5cab6; outline:1px solid #d5cab6; outline-offset:-3.4mm;
  display:flex; flex-direction:column; justify-content:space-between; break-after:page; overflow:hidden;}
.cv-top{display:flex; justify-content:space-between; align-items:center; font-family:var(--sans);
  font-size:8.2pt; letter-spacing:.16em; color:var(--ink2); padding-bottom:4mm; border-bottom:.6pt solid #cfc3ac;}
.cv-top-r{color:var(--muted);}
.cv-mid{padding-top:2mm;}
.cv-kicker{font-family:var(--sans); font-size:10pt; letter-spacing:.34em; color:var(--red); margin-bottom:4mm;}
.cv-title{font-family:var(--serif); font-weight:700; font-size:47pt; letter-spacing:.12em; line-height:1.16; margin:0; color:var(--ink);}
.cv-title small{display:block; font-size:21pt; letter-spacing:.3em; font-weight:500; color:var(--ink2); margin-top:4mm;}
.cv-rule{width:26mm; height:2.4pt; background:var(--red); margin:9mm 0 7mm;}
.cv-sub{font-family:var(--sans); font-size:11.6pt; letter-spacing:.16em; color:var(--ink2); font-weight:500; line-height:1.9;}
.cv-sub2{margin-top:4mm; font-family:var(--sans); font-size:8.8pt; letter-spacing:.22em; color:var(--muted); line-height:1.9;}
.cv-bottom{border-top:.6pt solid #cfc3ac; padding-top:5mm;}
.cv-stats{display:flex; align-items:flex-end;}
.cv-stat{padding-right:10mm; margin-right:10mm; border-right:.6pt solid #d8cdb9;}
.cv-stat b{display:block; font-family:var(--num); font-size:28pt; font-weight:400; line-height:1; color:var(--ink);}
.cv-stat b small{font-family:var(--serif); font-size:11pt; margin-left:1mm;}
.cv-stat span{display:block; font-family:var(--sans); font-size:8.4pt; letter-spacing:.22em; color:var(--muted); margin-top:2.4mm;}
.cv-stat-total{border-right:none; padding-right:0;}
.cv-stat-total b{color:var(--red);}
.cv-meta{display:flex; justify-content:space-between; font-family:var(--sans); font-size:7.4pt; color:var(--muted); letter-spacing:.04em; margin-top:7mm;}

/* ---------- 通用页 ---------- */
.page{padding-top:1mm; break-after:page;}
.pt-head{display:flex; align-items:baseline; justify-content:space-between; border-bottom:1.6pt solid var(--ink); padding-bottom:3mm; margin-bottom:5mm;}
.page-title{font-family:var(--serif); font-weight:700; font-size:24pt; letter-spacing:.16em; margin:0; line-height:1.25;}
.pt-en{font-family:var(--sans); font-size:8pt; letter-spacing:.3em; color:var(--muted);}
.lead{font-size:9.6pt; color:var(--ink2); margin-bottom:4.5mm; text-align:justify; line-height:1.75;}
.lead b{color:var(--ink);}

/* 使用说明 */
.howto{background:var(--tint); border:1px solid var(--line); padding:6mm 7mm 5mm; margin-bottom:5mm;}
.howto h3{font-family:var(--serif); font-size:13.5pt; letter-spacing:.08em; margin:0 0 3mm; color:var(--ink);}
.howto .h3r{color:var(--red); font-family:var(--num); margin-right:2mm;}
.howto ol{margin:0; padding-left:5.6mm;}
.howto li{margin-bottom:2.2mm; font-size:9.8pt; line-height:1.72; color:var(--ink2);}
.howto li b{color:var(--ink);}
.howto .grid3{display:flex; gap:4mm; margin-top:4mm;}
.howto .cell{flex:1; background:var(--card); border:1px solid var(--line); padding:3.6mm 4mm; font-size:9.2pt; line-height:1.7; color:var(--ink2);}
.howto .cell b{display:block; font-size:10.4pt; color:var(--red-deep); margin-bottom:1.6mm; letter-spacing:.04em;}

/* 速查表 */
table.ans{width:100%; border-collapse:collapse; table-layout:fixed;}
table.ans th{font-family:var(--sans); font-weight:500; font-size:7.4pt; letter-spacing:.08em; color:var(--muted); text-align:left; padding:0 1mm 1.2mm; border-bottom:1pt solid var(--ink);}
table.ans td{padding:0 1mm; height:6.3mm; border-bottom:.5pt solid var(--line2); font-size:7.8pt; vertical-align:middle; white-space:nowrap; overflow:hidden;}
table.ans tr.zebra td{background:#fbf9f3;}
table.ans .c-no{width:11mm; font-family:var(--num); color:var(--red); font-size:8.4pt;}
table.ans .c-ans{width:9mm; font-family:var(--num); font-weight:700; font-size:10pt; color:var(--ink);}
table.ans .c-src{width:20mm; font-family:var(--num); font-size:7.4pt; color:var(--ink2);}
table.ans .c-top{font-family:var(--sans); font-size:7.2pt; color:var(--ink2); letter-spacing:.01em;}
table.ans tr.sep td{border-bottom:none; height:5.6mm; background:none;}
table.ans .sep-tag{font-family:var(--sans); font-size:7.2pt; letter-spacing:.18em; color:var(--red);}

/* ---------- 章节头 ---------- */
.sec-head{break-before:page; padding-top:0;}
.sec-banner{display:flex; align-items:flex-end; justify-content:space-between; border-bottom:1.6pt solid var(--ink); padding-bottom:3.4mm; margin-bottom:4mm;}
.sec-no{font-family:var(--num); font-size:55pt; line-height:.8; color:var(--red); font-weight:400; margin-right:5mm;}
.sec-tt{font-family:var(--serif); font-weight:700; font-size:24pt; letter-spacing:.14em; margin:0; line-height:1.2;}
.sec-en{font-family:var(--sans); font-size:7.6pt; letter-spacing:.28em; color:var(--muted); margin-top:2mm;}
.sec-map{background:var(--tint); border:1px solid var(--line); padding:3.8mm 5mm; margin-bottom:5mm; font-size:9.4pt; line-height:1.75; color:var(--ink2);}
.sec-map b{font-family:var(--sans); font-size:8.2pt; letter-spacing:.16em; color:var(--red-deep); display:block; margin-bottom:1.4mm;}

/* ---------- 配图 ---------- */
.fig{margin:2.4mm 0 2.8mm; padding:0; break-inside:avoid;}
.fig-box{background:#fffdf8; border:.6pt solid var(--line); padding:3.2mm 3mm 2.4mm; display:flex; justify-content:center; align-items:center;}
.fig-box svg{display:block; width:100%; max-width:158mm; height:auto;}
.fig-box svg text{font-family:var(--serif);}
.fig-box svg .fg-num{font-family:var(--num);}
figcaption{font-family:var(--sans); font-size:7.8pt; color:var(--muted); text-align:center; margin-top:1.6mm; letter-spacing:.02em; line-height:1.5;}
figcaption b{font-family:var(--num); color:var(--red); font-weight:400; margin-right:1mm; letter-spacing:.02em;}

/* ---------- 题卡 ---------- */
.card{background:var(--card); border:1px solid var(--line); padding:4.1mm 5.2mm 3.8mm; margin-bottom:3.8mm; break-inside:auto;}
.card-top{display:flex; align-items:center; border-bottom:.6pt solid var(--line2); padding-bottom:2.4mm; margin-bottom:3mm; break-after:avoid;}
.card-no{font-family:var(--num); font-size:19pt; color:var(--red); line-height:1; min-width:15mm; font-weight:400;}
.card-meta{flex:1; padding-left:1mm;}
.card-topic{font-family:var(--serif); font-weight:700; font-size:11pt; letter-spacing:.03em; color:var(--ink); line-height:1.35;}
.card-src{font-family:var(--sans); font-size:7.6pt; letter-spacing:.08em; color:var(--muted); margin-top:.8mm;}
.ans-badge{flex:none; display:flex; align-items:center; border:1.2pt solid var(--red); color:var(--red-deep); height:9.6mm; padding:0 3.2mm 0 2.6mm; margin-left:3mm;}
.ans-badge em{font-family:var(--sans); font-style:normal; font-size:7.4pt; letter-spacing:.16em; margin-right:2mm; color:var(--red);}
.ans-badge b{font-family:var(--num); font-size:15pt; line-height:1; font-weight:700;}
.ans-why{font-family:var(--sans); font-size:7.8pt; color:var(--muted); margin:-1.4mm 0 2.2mm; letter-spacing:.02em; break-after:avoid;}
.ans-why b{color:var(--ink2); font-weight:500;}

.blk{margin-top:2.2mm;}
.blk-h{display:flex; align-items:center; margin-bottom:1.4mm; break-after:avoid;}
.blk-h .tag{font-family:var(--sans); font-size:7pt; letter-spacing:.14em; color:#fff; background:var(--ink); padding:.6mm 2mm; margin-right:2.2mm;}
.blk-h .tag.m{background:var(--red);}
.blk-h .tt{font-family:var(--serif); font-weight:700; font-size:10pt; letter-spacing:.1em; color:var(--ink);}
.blk-body{font-size:9.55pt; line-height:1.72; color:var(--ink2); text-align:justify;}
.blk-body b{color:var(--ink);}
.blk-body p+p{margin-top:1.4mm;}
.blk.method .blk-body{background:#fbf7ef; border-left:2.4pt solid var(--red); padding:2.6mm 3.6mm 2.4mm; color:var(--ink2);}
ul.steps,ol.steps{margin:1.2mm 0 0; padding-left:5.2mm;}
ol.steps li{list-style:decimal;}
ul.steps li{margin-bottom:1.1mm; line-height:1.74;}
.tip{margin-top:1.6mm; background:var(--red-soft); border-left:2pt solid var(--red); padding:1.6mm 3mm; font-size:9.1pt; line-height:1.64; color:#5a2a22; break-inside:avoid;}
.tip b{color:var(--red-deep);}
.eq{font-family:var(--math); font-style:normal;}
'''


def badge(a):
    return f'<div class="ans-badge"><em>答案</em><b>{a}</b></div>'


def render_card(idx, it, part):
    sec, name, en, a, b = None, None, None, None, None
    for s in SECTIONS:
        if s[3] <= idx <= s[4]:
            sec, name, en, a, b, _ = s
    src = f'{it["year"]} 年 · 原第 {it["orig"]} 题'
    head = (
        f'<div class="card" id="q{idx}">'
        f'<div class="card-top"><div class="card-no">{idx:02d}</div>'
        f'<div class="card-meta"><div class="card-topic">{it["topic"]}</div>'
        f'<div class="card-src">{src}</div></div>{badge(part["ans"])}</div>'
    )
    why = f'<div class="ans-why"><b>答案要点：</b>{pretty_math(fix_html(part.get("why", "")))}</div>' if part.get("why") else ""
    fig_html = ""
    fig = part.get("fig")
    if fig and isinstance(fig, dict) and fig.get("svg"):
        svg = fig["svg"].strip()
        cap = fix_html(fig.get("caption", ""))
        wstyle = f' style="max-width:{int(fig["w"])}mm"' if fig.get("w") else ""
        fig_html = (f'<figure class="fig"><div class="fig-box"{wstyle}>{svg}</div>'
                    f'<figcaption><b>图 {idx:02d}</b>　{cap}</figcaption></figure>')
    body = (
        f'{head}{why}{fig_html}'
        f'<div class="blk"><div class="blk-h"><span class="tag">第一部分</span><span class="tt">答案解析</span></div>'
        f'<div class="blk-body">{pretty_math(fix_html(part["analysis"]))}</div></div>'
        f'<div class="blk method"><div class="blk-h"><span class="tag m">第二部分</span><span class="tt">题型通法</span></div>'
        f'<div class="blk-body">{pretty_math(fix_html(part["method"]))}</div></div>'
        f'</div>'
    )
    return body


def build_html():
    items = load_items()
    parts = load_parts()
    missing = [i for i in range(1, 134) if i not in parts]
    if missing:
        raise SystemExit(f"missing parts: {missing}")

    # ---- 封面
    cover = '''
<div class="cover">
  <div class="cv-top"><span>管综错题集 · 做题版（五卷合订）</span><span class="cv-top-r">2017 / 2020 / 2023 / 2024 / 2025</span></div>
  <div class="cv-mid">
    <div class="cv-kicker">答 案 册 · 详 解 与 通 法</div>
    <div class="cv-title">答案册<small>逐题详解 · 题型通法</small></div>
    <div class="cv-rule"></div>
    <div class="cv-sub">133 道错题，每题两大部分：<br>第一部分写这套题的答案解析，过程写全；<br>第二部分讲这一题型的通法，学会这一题，也学会这一类。</div>
    <div class="cv-sub2">解析 · 通法 · 易错提醒 · 同类迁移</div>
  </div>
  <div class="cv-bottom">
    <div class="cv-stats">
      <div class="cv-stat"><b>133<small>题</small></b><span>逐 题 覆 盖</span></div>
      <div class="cv-stat"><b>9<small>组</small></b><span>按 题 型 归 类</span></div>
      <div class="cv-stat cv-stat-total"><b>2<small>部分</small></b><span>解 析 + 通 法</span></div>
    </div>
    <div class="cv-meta"><span>对应《管综错题集·做题版（五卷合订）》全书题号 01–133</span><span>整理：小九</span></div>
  </div>
</div>'''

    # ---- 使用说明
    howto = '''
<div class="page">
  <div class="pt-head"><h2 class="page-title">使用说明</h2><span class="pt-en">HOW TO USE THIS BOOK</span></div>
  <div class="lead">这本答案册与做题册逐题对应：<b>题号 01–133 与做题册完全一致</b>，每题先给答案与一句话要点，再给两部分正文。建议做完一整组题再看，而不是边做边对。</div>
  <div class="howto">
    <h3><span class="h3r">01</span>每题怎么读</h3>
    <div class="grid3">
      <div class="cell"><b>答案 / 要点</b>题卡右上角给字母，下方一行说明正确选项的内容，方便快速核对，避免只看字母不看内容。</div>
      <div class="cell"><b>第一部分 · 答案解析</b>把这套题的完整推导写出来：数学写列式与计算，条件充分性判断按“单独→联合”走完，逻辑先形式化或梳理论证结构再逐项对照。</div>
      <div class="cell"><b>第二部分 · 题型通法</b>提炼这一类题的通用步骤与识别信号，配易错提醒。做完一题要能迁移到同考点的新题。</div>
    </div>
  </div>
  <div class="howto">
    <h3><span class="h3r">02</span>建议用法</h3>
    <ol>
      <li><b>第一遍：</b>只对“答案 / 要点”，错题在旁边做记号，回到做题册的解题区重做，不急着看解析。</li>
      <li><b>第二遍：</b>重做仍错，再读第一部分，逐行核对卡在哪一步（列式、变形、逻辑翻译、选项方向）。</li>
      <li><b>第三遍：</b>合上答案册，把本题型的“第二部分 · 通法”复述一遍，再找同组相邻题验证是否真的会用。</li>
      <li><b>冲刺期：</b>只看每题的第二部分与速查表，把 133 题压成 9 组题型方法，考场上按方法识别信号。</li>
    </ol>
  </div>
  <div class="howto" style="margin-bottom:0">
    <h3><span class="h3r">03</span>符号与约定</h3>
    <ol>
      <li>条件充分性判断沿用联考定义：<b>A</b>（1）充分（2）不充分；<b>B</b>（2）充分（1）不充分；<b>C</b> 联合充分；<b>D</b> 单独都充分；<b>E</b> 联合也不充分。</li>
      <li>“<b>选非</b>”指题干问“除哪项外”，即选出<b>不能</b>支持/质疑的那一项；解析里会先判方向再排除。</li>
      <li>条件充分性判断的“反例”一律给出具体数值或具体对象，便于自查。</li>
    </ol>
  </div>
</div>'''

    # ---- 速查表（2-up）
    rows = []
    all_idx = []
    for s in SECTIONS:
        all_idx.extend(range(s[3], s[4] + 1))
    for s in SECTIONS:
        sec, name, en, a, b, _ = s
        rng = list(range(a, b + 1))
        half = (len(rng) + 1) // 2
        left, right = rng[:half], rng[half:]
        rows.append(f'<tr class="sep"><td colspan="8"><span class="sep-tag">{sec}　{name}</span></td></tr>')
        for i in range(half):
            cells = []
            for group in (left, right):
                if i < len(group):
                    idx = group[i]
                    p = parts[idx]
                    it = items[idx]
                    cells.append(
                        f'<td class="c-no">{idx:02d}</td><td class="c-ans">{p["ans"]}</td>'
                        f'<td class="c-src">{it["year"]}·{it["orig"]}</td><td class="c-top">{it["topic"]}</td>'
                    )
                else:
                    cells.append('<td></td><td></td><td></td><td></td>')
            z = ' class="zebra"' if i % 2 else ''
            rows.append(f'<tr{z}>' + ''.join(cells) + '</tr>')
    ans_tbl = (
        '<div class="page" style="break-after:page">'
        '<div class="pt-head"><h2 class="page-title">速查答案表</h2><span class="pt-en">QUICK ANSWER KEY</span></div>'
        '<div class="lead">按全书题号 01–133 排列，左半、右半各一栏，行内给出答案字母、年份与原题号、题型考点。只用于快速核对；错题请回到对应题号读解析与通法。</div>'
        '<table class="ans"><colgroup>'
        '<col style="width:11mm"><col style="width:9mm"><col style="width:20mm"><col>'
        '<col style="width:11mm"><col style="width:9mm"><col style="width:20mm"><col>'
        '</colgroup><thead><tr>'
        '<th>题号</th><th>答案</th><th>来源</th><th>题型 · 考点</th>'
        '<th>题号</th><th>答案</th><th>来源</th><th>题型 · 考点</th>'
        '</tr></thead><tbody>' + ''.join(rows) + '</tbody></table></div>'
    )

    # ---- 章节
    sec_html = []
    for s in SECTIONS:
        sec, name, en, a, b, mp = s
        n = b - a + 1
        sec_html.append(
            f'<div class="sec-head">'
            f'<div class="sec-banner"><div style="display:flex;align-items:flex-end">'
            f'<div class="sec-no">{sec}</div><div><h2 class="sec-tt">{name}</h2><div class="sec-en">{en}</div></div></div>'
            f'<div class="pt-en">{n} 题 · {a:02d}–{b:02d}</div></div>'
            f'<div class="sec-map"><b>本组题型地图</b>{mp}</div>'
        )
        for idx in range(a, b + 1):
            sec_html.append(render_card(idx, items[idx], parts[idx]))
        sec_html.append('</div>')

    html = f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>管综错题集·做题版（五卷合订）· 答案册</title>
<style>{CSS}</style></head>
<body>
{cover}
{howto}
{ans_tbl}
{''.join(sec_html)}
</body></html>'''
    return html


def render(html_path, pdf_path):
    from playwright.sync_api import sync_playwright
    footer = """
<div style="width:100%; font-family:'NSans','Microsoft YaHei',sans-serif; font-size:7pt; color:#8d8a82;
            padding:0 15mm; display:flex; justify-content:space-between; align-items:center; letter-spacing:.06em;">
  <span>管综错题集 · 做题版（五卷合订）· 答案册（详解 + 通法）</span>
  <span style="font-family:Georgia,serif; font-size:8pt; letter-spacing:.04em;">
    <span class="pageNumber"></span><span style="color:#c9c2b4;"> / </span><span class="totalPages"></span>
  </span>
</div>"""
    with sync_playwright() as p:
        browser = p.chromium.launch(**chromium_kwargs())
        page = browser.new_page(viewport={"width": 720, "height": 1000})
        page.goto("file:///" + html_path.replace("\\", "/"))
        page.emulate_media(media="print")
        page.wait_for_timeout(1200)
        page.pdf(path=pdf_path, format="A4", print_background=True,
                 display_header_footer=True, header_template="<div></div>", footer_template=footer,
                 margin={"top": "12mm", "bottom": "13mm", "left": "15mm", "right": "15mm"})
        browser.close()


def add_toc(pdf_path):
    import pymupdf
    doc = pymupdf.open(pdf_path)
    pages = []
    for i in range(len(doc)):
        flat = re.sub(r"\s+", "", doc[i].get_text())
        if "本组题型地图" in flat:
            pages.append(i + 1)
    toc = [[1, "封面", 1], [1, "使用说明", 2], [1, "速查答案表", 3]]
    for s, pg in zip(SECTIONS, pages):
        toc.append([1, f"{s[0]}  {s[1]}", pg])
    doc.set_toc(toc)
    doc.set_metadata({
        "title": "管综错题集·做题版（五卷合订）· 答案册（详解 + 通法）",
        "author": "整理：小九",
        "subject": "133 题逐题解析 + 题型通法（含示意图）",
        "keywords": "管理类联考, 199, 管综, 错题集, 答案册, 解析, 通法",
        "creator": "WorkBuddy",
    })
    tmp = pdf_path + ".tmp"
    doc.save(tmp, garbage=3, deflate=True)
    doc.close()
    os.replace(tmp, pdf_path)


def main():
    html = build_html()
    open(OUT_HTML, "w", encoding="utf-8").write(fix_fonts(html))
    render(OUT_HTML, OUT_PDF)
    add_toc(OUT_PDF)
    import pymupdf
    d = pymupdf.open(OUT_PDF)
    print("pages:", len(d), "size:", os.path.getsize(OUT_PDF))
    print("toc:", d.get_toc())
    d.close()


if __name__ == "__main__":
    main()
