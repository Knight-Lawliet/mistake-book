PY ?= python
PAPER ?= guanzong-2025
YEAR ?= 2025

.PHONY: book check legacy-year legacy-workbook legacy-workbook-bw legacy-key legacy-key-bw legacy-all clean

# Generic engine: any paper JSON -> mistake book PDF
book:
	$(PY) tools/book.py --paper $(PAPER)

# Validate every paper JSON in papers/
check:
	$(PY) tools/check.py

# ---- Guanzong preset (legacy, 199 Management Joint Exam data only) ----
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
