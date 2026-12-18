# -*- coding: utf-8 -*-
"""把 data/questions/<年份>.py 读成统一结构，供合订版使用。"""
import os
import importlib.util

from paths import QUESTIONS

YEARS = [2017, 2020, 2023, 2024, 2025]


def load_content(year):
    """按年份加载 data/questions/<year>.py 模块。"""
    path = os.path.join(QUESTIONS, f"{year}.py")
    spec = importlib.util.spec_from_file_location(f"content_{year}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _groups(year, mod):
    if year == 2025:
        return list(mod.GROUPS)
    g = getattr(mod, "GROUP_54_55", None)
    if g:
        return [g]
    return []


def load_all():
    """返回 units 列表。每个 unit = 一道独立题，或一个共用题组的 2 道小题。
    统一字段:
      year, orig (原题号显示: '02' 或 '54·55'), kind, topic, mode, payload
    """
    units = []
    for y in YEARS:
        mod = load_content(y)
        for q in mod.MATH_A:
            units.append(dict(year=y, orig=f"{q['no']:02d}", kind="问题求解", mode="mathA",
                              topic=q.get("topic", ""), payload=q))
        for q in mod.MATH_B:
            units.append(dict(year=y, orig=f"{q['no']:02d}", kind="条件充分性判断", mode="mathB",
                              topic=q.get("topic", ""), payload=q))
        for q in mod.LOGIC:
            # 2023 的 content 里没有 subs；其余年份的 LOGIC 都是单题
            units.append(dict(year=y, orig=f"{q['no']:02d}", kind=q.get("kind", ""), mode="logic",
                              topic=q.get("topic", ""), payload=q))
        for g in _groups(y, mod):
            subs = g["subs"]
            orig = "·".join(f"{s['no']:02d}" for s in subs)
            if len(subs) == 1:
                # 单小题题组：当成普通单题处理，题干用 shared
                s = subs[0]
                payload = dict(no=s["no"], kind=g.get("kind", ""), topic=g.get("topic", ""),
                               stem=list(g["shared"]), ask=s["ask"], opts=s["opts"],
                               optcols=s.get("optcols", "cols-1"), mod=g.get("mod", ""))
                units.append(dict(year=y, orig=orig, kind=g.get("kind", ""), mode="logic",
                                  topic=g.get("topic", ""), payload=payload))
            else:
                units.append(dict(year=y, orig=orig, kind=g.get("kind", ""), mode="group",
                                  topic=g.get("topic", ""), payload=g))
    return units


if __name__ == "__main__":
    import io
    import sys
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    us = load_all()
    from collections import Counter
    c = Counter(u["kind"] for u in us)
    n_items = sum(len(u["payload"]["subs"]) if u["mode"] == "group" else 1 for u in us)
    print("units:", len(us), "items:", n_items)
    for k, v in c.most_common():
        print(f"  {k}: {v}")
    print("--- by year ---")
    for y in YEARS:
        sub = [u for u in us if u["year"] == y]
        ni = sum(len(u["payload"]["subs"]) if u["mode"] == "group" else 1 for u in sub)
        print(y, "units", len(sub), "items", ni, dict(Counter(u["mode"] for u in sub)))
