# -*- coding: utf-8 -*-
"""数据自检：题量统计、答案覆盖、与标准答案表一致性。"""
import os
import sys
import json
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from paths import ANSWERS
from load import load_all, YEARS


def main():
    units = load_all()
    n_items = sum(len(u["payload"]["subs"]) if u["mode"] == "group" else 1 for u in units)
    print(f"题目单元 {len(units)}，题目总数 {n_items}")
    for y in YEARS:
        sub = [u for u in units if u["year"] == y]
        ni = sum(len(u["payload"]["subs"]) if u["mode"] == "group" else 1 for u in sub)
        print(f"  {y}: {ni} 题")

    ans = {}
    for i in range(1, 7):
        p = os.path.join(ANSWERS, f"p0{i}.json")
        if os.path.exists(p):
            d = json.load(open(p, encoding="utf-8"))
            ans.update({int(k): v for k, v in d.items()})
    missing = [i for i in range(1, n_items + 1) if i not in ans]
    print(f"答案覆盖：{len(ans)} / {n_items}" + (f"，缺失 {missing}" if missing else "，无缺号"))

    exp_path = os.path.join(ANSWERS, "expected.json")
    mism = []
    if os.path.exists(exp_path):
        exp = json.load(open(exp_path, encoding="utf-8"))
        for k in sorted(ans):
            e = exp.get(str(k))
            a = (ans[k].get("ans") or "").strip().upper()
            if e and a and e.strip().upper() != a:
                mism.append((k, e, a))
        print(f"与 expected.json 不一致：{len(mism)}" + (f" {mism[:10]}" if mism else ""))

    ok = not missing and not mism
    print("CHECK OK" if ok else "CHECK FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
