# -*- coding: utf-8 -*-
"""通用数据自检：校验 papers/*.json 的结构、题号唯一性、选项与答案格式。

用法：
  python tools/check.py                 # 校验 papers/ 下全部试卷
  python tools/check.py papers/x.json   # 校验指定文件
"""
import os
import sys
import json
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from paths import PAPERS


def check_paper(path):
    errs, warns = [], []
    name = os.path.basename(path)
    try:
        paper = json.load(open(path, encoding="utf-8"))
    except Exception as e:
        return [f"JSON 解析失败: {e}"], []

    sections = paper.get("sections") or []
    if not sections:
        errs.append("缺少 sections")
    sec_ids = [s.get("id") for s in sections]
    if len(set(sec_ids)) != len(sec_ids) or None in sec_ids:
        errs.append("sections 的 id 缺失或重复")
    by_id = {s.get("id"): s for s in sections}

    qs = paper.get("questions") or []
    if not qs:
        errs.append("缺少 questions")

    seen = {}
    n_items = 0
    n_choice = 0
    n_ans = 0
    for q in qs:
        if "subs" in q:
            nos = [s.get("no") for s in q["subs"]]
            if len(nos) < 2:
                warns.append(f"题组 {q.get('no')} 只有 {len(nos)} 个小题")
            targets = [(s.get("no"), s) for s in q["subs"]]
            q["_is_group"] = True
        else:
            nos = [q.get("no")]
            targets = [(q.get("no"), q)]
        for no, t in targets:
            if no is None:
                errs.append(f"题目缺少 no: {str(q)[:40]}")
                continue
            key = str(no)
            if key in seen:
                errs.append(f"题号重复: {no}")
            seen[key] = True
            n_items += 1
            opts = t.get("options")
            if opts:
                n_choice += 1
                if not (2 <= len(opts) <= 8):
                    errs.append(f"第 {no} 题选项数 {len(opts)} 不在 2–8 之间")
                for o in opts:
                    if not isinstance(o, str) or not o.strip():
                        warns.append(f"第 {no} 题有空选项")
                        break
            elif "answer" in t:
                pass
            ans = t.get("answer")
            if ans:
                n_ans += 1
                a = str(ans.get("ans", "")).strip().upper()
                if opts and not (len(a) == 1 and "A" <= a <= chr(64 + len(opts))):
                    errs.append(f"第 {no} 题答案 '{a}' 不在 A–{chr(64 + len(opts))} 内")
                if not ans.get("analysis"):
                    warns.append(f"第 {no} 题答案缺少 analysis")

    # section 引用
    for q in qs:
        sid = q.get("section")
        if sid is None:
            errs.append(f"题目 {q.get('no')} 没有 section")
        elif sid not in by_id:
            errs.append(f"题目 {q.get('no')} 的 section '{sid}' 未在 sections 中定义")

    # stats 引用
    for g in paper.get("stats") or []:
        for sid in g.get("sections", []):
            if sid not in by_id:
                errs.append(f"stats '{g.get('name')}' 引用了不存在的 section '{sid}'")

    print(f"[{name}] 题目 {n_items} 项（选择题 {n_choice}，含答案 {n_ans}），板块 {len(sections)} 个")
    for w in warns[:8]:
        print("  warn:", w)
    for e in errs[:12]:
        print("  ERROR:", e)
    return errs, warns


def main():
    args = sys.argv[1:]
    files = args or sorted(
        os.path.join(PAPERS, f) for f in os.listdir(PAPERS) if f.endswith(".json")
    )
    if not files:
        print("papers/ 下没有试卷 JSON")
        sys.exit(1)
    bad = 0
    for p in files:
        errs, _ = check_paper(p)
        bad += len(errs)
    print("CHECK OK" if bad == 0 else f"CHECK FAIL（{bad} 个错误）")
    sys.exit(0 if bad == 0 else 1)


if __name__ == "__main__":
    main()
