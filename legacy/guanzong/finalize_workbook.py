# -*- coding: utf-8 -*-
import os, sys, json, hashlib, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
_TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools")
sys.path.insert(0, _TOOLS)
from paths import DIST, out_dir

WORK = out_dir("workbook")
PDF = os.path.join(DIST, "管综错题集·做题版（五卷合订）.pdf")
TMP = os.path.join(WORK, "_final_tmp.pdf")
meta = json.load(open(os.path.join(WORK, "_meta.json"), encoding="utf-8"))
pages = meta["pages"]
import fitz

titles = [
    ("使用说明", 2),
    ("目录", 3),
    ("01  数学 · 问题求解", pages["P01"]),
    ("02  数学 · 条件充分性判断", pages["P02"]),
    ("03  逻辑 · 形式逻辑", pages["P03"]),
    ("04  逻辑 · 加强支持", pages["P04"]),
    ("05  逻辑 · 削弱质疑", pages["P05"]),
    ("06  逻辑 · 解释与论证评价", pages["P06"]),
    ("07  逻辑 · 推论题", pages["P07"]),
    ("08  逻辑 · 综合推理", pages["P08"]),
    ("09  逻辑 · 分析推理", pages["P09"]),
    ("附  来源索引", pages["P_APP"]),
]
doc = fitz.open(PDF)
before = {}
for p in sorted({1, 4, pages["P01"], pages["P03"], pages["P08"], pages["P_APP"], len(doc)}):
    before[p] = hashlib.md5(doc[p - 1].get_pixmap(dpi=72).samples).hexdigest()
n_before = len(doc)

doc.set_toc([[1, "封面", 1]] + [[1, t, p] for t, p in titles])
doc.set_metadata({
    "title": "管综错题集 · 做题版（五卷合订）",
    "author": "整理：小九",
    "subject": "2017 / 2020 / 2023 / 2024 / 2025 五份管综错题集合并 · 同型归并 · 组内乱序 · 做题版",
    "keywords": "管理类联考, 199, 管综, 错题集, 做题版, 数学, 逻辑",
    "creator": "WorkBuddy",
    "producer": "Chromium / PyMuPDF",
})
doc.save(TMP, garbage=3, deflate=True)
doc.close()

doc2 = fitz.open(TMP)
assert len(doc2) == n_before, (len(doc2), n_before)
after = {}
for p in before:
    after[p] = hashlib.md5(doc2[p - 1].get_pixmap(dpi=72).samples).hexdigest()
same = all(before[p] == after[p] for p in before)
print("pages:", len(doc2), "render same:", same, "size:", os.path.getsize(TMP))
print("toc entries:", len(doc2.get_toc()))
for t in doc2.get_toc():
    print("  ", t)
print("meta:", {k: v for k, v in doc2.metadata.items() if v})
doc2.close()
if same:
    shutil.move(TMP, PDF)
    print("replaced final pdf")
else:
    print("RENDER DIFF - not replaced")
