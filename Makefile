PY ?= python
PAPER ?= guanzong-2025
YEAR ?= 2025

.PHONY: book check legacy-year legacy-workbook legacy-key legacy-key-bw legacy-all clean

# 通用引擎：任意试卷 JSON → 错题集 PDF
book:
	$(PY) tools/book.py --paper $(PAPER)

# 校验 papers/ 下全部试卷 JSON
check:
	$(PY) tools/check.py

# ---- 管综精修版（legacy，仅 199 管综示例数据） ----
legacy-year:
	$(PY) legacy/guanzong/year_$(YEAR).py

legacy-workbook:
	$(PY) legacy/guanzong/workbook.py
	$(PY) legacy/guanzong/finalize_workbook.py

legacy-workbook-bw:
	$(PY) legacy/guanzong/workbook_bw.py

legacy-key:
	$(PY) legacy/guanzong/answer_key.py

legacy-key-bw:
	$(PY) legacy/guanzong/answer_key_bw.py

legacy-all: legacy-year legacy-workbook legacy-workbook-bw legacy-key legacy-key-bw

clean:
	$(PY) -c "import shutil; shutil.rmtree('build', ignore_errors=True)"
