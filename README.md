# Messy CSV → AI Data Pipeline + Natural Language SQL

This repository contains a production-oriented reference implementation for:

- ingesting messy shipment CSVs
- cleaning and normalizing them deterministically
- loading them into DuckDB
- answering natural-language questions with safe text-to-SQL
- exposing the workflow through FastAPI, Streamlit, and CLI scripts

## Highlights

- deterministic sample-data generation for local demos and tests
- explicit data-quality reporting
- read-only SQL validation before execution
- provider-agnostic LLM abstraction using OpenAI-compatible APIs
- idempotent ingestion

## Quick Start

1. Create a virtual environment and install dependencies.
2. Copy `.env.example` to `.env` if you want to configure an LLM.
3. Generate sample data:

```bash
python scripts/generate_sample_data.py
```

4. Ingest cleaned data into DuckDB:

```bash
python scripts/ingest.py
```

5. Ask a question from the CLI:

```bash
python scripts/query.py "Which carrier had the most delayed shipments?"
```

6. Run the API:

```bash
uvicorn src.api.main:app --reload
```

7. Run the Streamlit UI:

```bash
streamlit run app/streamlit_app.py
```

## Environment Variables

- `LLM_API_KEY`
- `LLM_MODEL`
- `LLM_BASE_URL`
- `DATABASE_PATH`
- `RAW_DATA_DIR`
- `PROCESSED_DATA_DIR`
- `SAMPLE_DATA_DIR`

## Tests

```bash
pytest
```

