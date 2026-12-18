PY ?= python
YEAR ?= 2025

.PHONY: year workbook workbook-bw key key-bw all check clean

# 单年错题集（内置精修版）：make year YEAR=2025
year:
	$(PY) tools/year_$(YEAR).py

# 合订做题版（彩色）：分组 → 乱序 → 渲染 → 书签
workbook:
	$(PY) tools/workbook.py
	$(PY) tools/finalize_workbook.py

# 合订做题版 · 黑白打印成册版
workbook-bw:
	$(PY) tools/workbook_bw.py

# 答案册（彩色）
key:
	$(PY) tools/answer_key.py

# 答案册 · 黑白打印成册版
key-bw:
	$(PY) tools/answer_key_bw.py

# 数据自检
check:
	$(PY) tools/check.py

all: check year workbook workbook-bw key key-bw

clean:
	$(PY) -c "import shutil; shutil.rmtree('build', ignore_errors=True)"
