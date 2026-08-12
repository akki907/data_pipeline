#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

PYTHON_BIN="${PYTHON_BIN:-}"
if [[ -z "${PYTHON_BIN}" ]]; then
  if [[ -x "${ROOT_DIR}/.venv/bin/python" ]]; then
    PYTHON_BIN="${ROOT_DIR}/.venv/bin/python"
  else
    PYTHON_BIN="python3"
  fi
fi

run_python() {
  "${PYTHON_BIN}" "$@"
}

if [[ ! -f "${ROOT_DIR}/data/raw/shipments.csv" ]]; then
  run_python "${ROOT_DIR}/scripts/generate_sample_data.py"
fi

run_python "${ROOT_DIR}/scripts/ingest.py"

MODE="${1:-streamlit}"
case "${MODE}" in
  api)
    exec "${PYTHON_BIN}" -m uvicorn src.api.main:app --host 127.0.0.1 --port "${PORT:-8000}"
    ;;
  streamlit|ui|"")
    exec "${PYTHON_BIN}" -m streamlit run "${ROOT_DIR}/app/streamlit_app.py" --server.address 127.0.0.1 --server.port "${PORT:-8501}"
    ;;
  *)
    echo "Usage: ./start.sh [streamlit|api]" >&2
    exit 1
    ;;
esac
