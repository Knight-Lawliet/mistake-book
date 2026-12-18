# -*- coding: utf-8 -*-
"""Convert the legacy guanzong data (questions/*.py + answers + items.json)
into generic paper JSON: papers/guanzong-<year>.json (questions, sections, answers).

Run once; afterwards tools/book.py reads papers/*.json directly.
"""
import os
import sys
import json
import copy
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from paths import PAPERS, QUESTIONS, ANSWERS, INDEX  # noqa: E402

YEARS = [2017, 2020, 2023, 2024, 2025]

SECTIONS = [
    dict(id="math-a", title="数学 · 问题求解", short="数学 · 求解",
         en="MATHEMATICS · PROBLEM SOLVING",
         desc="共 {n} 题，每题 3 分。选项较短，建议每题限时 2 分钟，答案与订正直接写在题下留白处。",
         range=[1, 15], optcols="cols-5"),
    dict(id="math-b", title="数学 · 条件充分性判断", short="数学 · 条件",
         en="MATHEMATICS · DATA SUFFICIENCY",
         desc="共 {n} 题，每题 3 分。先看题干结论，再分别检验条件（1）（2）；订正时写清判断依据，而不是只写字母。",
         range=[16, 25],
         rule={"title": "条件充分性判断 · 统一选项", "items": [
             ["A", "条件（1）充分，但条件（2）不充分"],
             ["B", "条件（2）充分，但条件（1）不充分"],
             ["C", "条件（1）和（2）单独都不充分，但联合起来充分"],
             ["D", "条件（1）充分，条件（2）也充分"],
             ["E", "条件（1）和（2）单独都不充分，联合起来也不充分"],
         ]}),
    dict(id="logic", title="逻辑推理", short="逻辑",
         en="LOGIC · CRITICAL REASONING",
         desc="共 {n} 题，每题 2 分。题干较长，先圈出结论与关键词，再逐项比对。",
         range=[26, 55], optcols="cols-1"),
]

EXTRA_KEYS = ("fig", "figw", "note", "extra", "extra_pos")


def load_year(year):
    path = os.path.join(QUESTIONS, f"{year}.py")
    spec = importlib.util.spec_from_file_location(f"content_{year}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _copy_extra(src, dst):
    for k in EXTRA_KEYS:
        if src.get(k):
            dst[k] = src[k]


def conv_math_a(q):
    d = dict(no=q["no"], section="math-a", type=q.get("kind") or "问题求解",
             topic=q.get("topic", ""), stem=q.get("stem", ""), options=q.get("opts", []))
    if q.get("optcols"):
        d["optcols"] = q["optcols"]
    _copy_extra(q, d)
    return d


def conv_math_b(q):
    d = dict(no=q["no"], section="math-b", type=q.get("kind") or "条件充分性判断",
             topic=q.get("topic", ""), stem=q.get("stem", ""), conds=q.get("conds", []))
    _copy_extra(q, d)
    return d


def conv_logic(q):
    d = dict(no=q["no"], section="logic", type=q.get("kind") or "逻辑推理",
             topic=q.get("topic", ""), stem=q.get("stem", []),
             ask=q.get("ask", ""), options=q.get("opts", []))
    if q.get("optcols"):
        d["optcols"] = q["optcols"]
    _copy_extra(q, d)
    return d


def conv_group(g):
    subs = []
    for s in g["subs"]:
        sd = dict(no=s["no"], ask=s.get("ask", ""), options=s.get("opts", []))
        if s.get("optcols"):
            sd["optcols"] = s["optcols"]
        if s.get("stem"):
            sd["stem"] = s["stem"]
        if s.get("conds"):
            sd["conds"] = s["conds"]
        subs.append(sd)
    d = dict(no=g.get("no", ""), section="logic", type=g.get("kind") or "逻辑推理",
             topic=g.get("topic", ""), shared=g.get("shared", []), subs=subs)
    _copy_extra(g, d)
    return d


def conv_single_group(g):
    """A group with a single sub-question (e.g. Q55 in 2024): fold it into a normal question; shared material becomes the stem."""
    s = g["subs"][0]
    d = dict(no=s["no"], section="logic", type=g.get("kind") or "逻辑推理",
             topic=g.get("topic", ""), stem=g.get("shared", []),
             ask=s.get("ask", ""), options=s.get("opts", []))
    if s.get("optcols"):
        d["optcols"] = s["optcols"]
    _copy_extra(g, d)
    return d


def main():
    parts = {}
    for i in range(1, 7):
        d = json.load(open(os.path.join(ANSWERS, f"p0{i}.json"), encoding="utf-8"))
        for k, v in d.items():
            parts[int(k)] = v
    items = json.load(open(os.path.join(INDEX, "items.json"), encoding="utf-8"))

    for year in YEARS:
        mod = load_year(year)
        groups = list(getattr(mod, "GROUPS", []))
        g = getattr(mod, "GROUP_54_55", None)
        if g and g not in groups:
            groups.append(g)
        questions = [conv_math_a(q) for q in mod.MATH_A]
        questions += [conv_math_b(q) for q in mod.MATH_B]
        questions += [conv_logic(q) for q in mod.LOGIC]
        questions += [conv_group(g) if len(g["subs"]) > 1 else conv_single_group(g) for g in groups]

        # Attach answers to the matching question / sub-question (by the combined numbering in items.json)
        n_ans = 0
        for it in items:
            if it["year"] != year:
                continue
            if it["mode"] == "group":
                subs_nos = [s["no"] for s in it["payload"]["subs"]]
                target = next(q for q in questions if q.get("subs") and [s["no"] for s in q["subs"]] == subs_nos)
                for idx in range(it["a"], it["b"] + 1):
                    if idx in parts:
                        target["subs"][idx - it["a"]]["answer"] = parts[idx]
                        n_ans += 1
            else:
                no = int(it["orig"])
                target = next(q for q in questions if not q.get("subs") and q["no"] == no)
                if it["a"] in parts:
                    target["answer"] = parts[it["a"]]
                    n_ans += 1

        paper = dict(
            id=f"guanzong-{year}",
            lang="zh",
            title=f"{year}管综错题集",
            big=str(year),
            exam="199 管理类联考 · 综合能力",
            paper=f"{year} 年全国硕士研究生招生考试",
            paper_label=f"{year} 年管综",
            subtitle="管理类联考综合能力 · 真题错题整理",
            tagline="只收错题 · 不附答案 · 留白重做",
            date="2026.12.18",
            footer=f"{year} 管综 · 错题集",
            pool=57,
            sections=copy.deepcopy(SECTIONS),
            stats=[{"name": "数学", "sections": ["math-a", "math-b"]},
                   {"name": "逻辑", "sections": ["logic"]}],
            questions=questions,
        )
        out = os.path.join(PAPERS, f"guanzong-{year}.json")
        json.dump(paper, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"{year}: {len(questions)} questions, {n_ans} answers attached -> {out}")


if __name__ == "__main__":
    main()
