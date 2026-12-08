PYTHON ?= python
.PHONY: prepare train test plots api
prepare:
	$(PYTHON) -m src.prepare
train:
	OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 $(PYTHON) -m src.train --sample 30000 --jobs 2
test:
	$(PYTHON) -m pytest --cov=src --cov=api --cov-report=term-missing
plots:
	$(PYTHON) -m src.plots
api:
	$(PYTHON) -m uvicorn api.main:app --host 127.0.0.1 --port 8000
