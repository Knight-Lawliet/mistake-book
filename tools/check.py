# -*- coding: utf-8 -*-
"""Paper JSON validator: structure, unique question numbers, options and answer format.

Usage:
  python tools/check.py                 # validate every paper in papers/
  python tools/check.py papers/x.json   # validate specific files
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
        return [f"JSON parse error: {e}"], []

    sections = paper.get("sections") or []
    if not sections:
        errs.append("missing sections")
    sec_ids = [s.get("id") for s in sections]
    if len(set(sec_ids)) != len(sec_ids) or None in sec_ids:
        errs.append("section id missing or duplicated")
    by_id = {s.get("id"): s for s in sections}

    qs = paper.get("questions") or []
    if not qs:
        errs.append("missing questions")

    seen = {}
    n_items = 0
    n_choice = 0
    n_ans = 0
    for q in qs:
        if "subs" in q:
            nos = [s.get("no") for s in q["subs"]]
            if len(nos) < 2:
                warns.append(f"group {q.get('no')} has only {len(nos)} sub-question(s)")
            targets = [(s.get("no"), s) for s in q["subs"]]
        else:
            nos = [q.get("no")]
            targets = [(q.get("no"), q)]
        for no, t in targets:
            if no is None:
                errs.append(f"question has no 'no': {str(q)[:40]}")
                continue
            key = str(no)
            if key in seen:
                errs.append(f"duplicate question number: {no}")
            seen[key] = True
            n_items += 1
            opts = t.get("options")
            if opts:
                n_choice += 1
                if not (2 <= len(opts) <= 8):
                    errs.append(f"question {no}: {len(opts)} options (expected 2–8)")
                for o in opts:
                    if not isinstance(o, str) or not o.strip():
                        warns.append(f"question {no}: empty option")
                        break
            ans = t.get("answer")
            if ans:
                n_ans += 1
                a = str(ans.get("ans", "")).strip().upper()
                if opts and not (len(a) == 1 and "A" <= a <= chr(64 + len(opts))):
                    errs.append(f"question {no}: answer '{a}' is outside A–{chr(64 + len(opts))}")
                if not ans.get("analysis"):
                    warns.append(f"question {no}: answer has no analysis")

    # section references
    for q in qs:
        sid = q.get("section")
        if sid is None:
            errs.append(f"question {q.get('no')} has no section")
        elif sid not in by_id:
            errs.append(f"question {q.get('no')} references undefined section '{sid}'")

    # stats references
    for g in paper.get("stats") or []:
        for sid in g.get("sections", []):
            if sid not in by_id:
                errs.append(f"stats '{g.get('name')}' references undefined section '{sid}'")

    print(f"[{name}] {n_items} items ({n_choice} with options, {n_ans} with answers), {len(sections)} sections")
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
        print("no paper JSON found in papers/")
        sys.exit(1)
    bad = 0
    for p in files:
        errs, _ = check_paper(p)
        bad += len(errs)
    print("CHECK OK" if bad == 0 else f"CHECK FAIL ({bad} error(s))")
    sys.exit(0 if bad == 0 else 1)


if __name__ == "__main__":
    main()
