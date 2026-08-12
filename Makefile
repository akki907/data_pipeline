SHELL := /bin/bash

ROOT_DIR := $(abspath $(dir $(lastword $(MAKEFILE_LIST))))
PYTHON ?= .venv/bin/python
UV ?= uv
UV_CACHE_DIR ?= .uv-cache

.PHONY: help setup sync sample-data ingest query api ui test compile check clean

help:
	@printf "%s\n" \
		"Targets:" \
		"  setup        Create/update the virtual environment and install dependencies" \
		"  sync         Sync runtime dependencies with uv" \
		"  sample-data  Generate deterministic sample CSVs" \
		"  ingest       Clean and load CSVs into DuckDB" \
		"  query        Run a natural-language query: make query Q='...'" \
		"  api          Start the FastAPI app with uvicorn" \
		"  ui           Start the Streamlit app" \
		"  test         Run the test suite" \
		"  compile      Byte-compile the source tree" \
		"  check        Run compile + test" \
		"  clean        Remove local caches and generated data"

setup: sync

sync:
	UV_CACHE_DIR=$(UV_CACHE_DIR) $(UV) sync --extra dev

sample-data:
	$(PYTHON) scripts/generate_sample_data.py

ingest:
	$(PYTHON) scripts/ingest.py

query:
	@if [[ -z "$$Q" ]]; then \
		echo "Usage: make query Q='Which carrier had the most delayed shipments?'" >&2; \
		exit 1; \
	fi
	$(PYTHON) scripts/query.py "$$Q"

api:
	$(PYTHON) -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000

ui:
	$(PYTHON) -m streamlit run app/streamlit_app.py --server.address 127.0.0.1 --server.port 8501

test:
	UV_CACHE_DIR=$(UV_CACHE_DIR) $(UV) run pytest -q

compile:
	$(PYTHON) -m compileall src scripts tests

check: compile test

clean:
	rm -rf .pytest_cache .mypy_cache .ruff_cache .uv-cache data/raw data/sample data/processed __pycache__

