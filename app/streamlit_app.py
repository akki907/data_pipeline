from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
import streamlit as st

from src.config import AppConfig
from src.database.repository import DuckDbRepository
from src.ingestion.service import IngestionService
from src.query.executor import QueryExecutor
from src.query.service import QueryService
from src.text_to_sql.agent import TextToSqlAgent, build_llm_client
from src.text_to_sql.schema_provider import SchemaProvider
from src.text_to_sql.sql_validator import SqlValidator


st.set_page_config(page_title="Messy CSV AI Pipeline", layout="wide")
st.title("Messy CSV → AI Data Pipeline")

config = AppConfig.from_env()
config.ensure_directories()
repository = DuckDbRepository(config.database_path)
ingestion_service = IngestionService(config, repository)
query_service = QueryService(
    repository=repository,
    schema_provider=SchemaProvider(repository),
    agent=TextToSqlAgent(build_llm_client(config)),
    validator=SqlValidator(),
    executor=QueryExecutor(repository),
)

with st.sidebar:
    st.header("Data Actions")
    if st.button("Ingest CSVs"):
        outcome = ingestion_service.ingest()
        st.success(f"Ingested {outcome.quality_report.rows_accepted} rows")
        st.json(outcome.quality_report.model_dump())
    st.subheader("Latest Quality Report")
    st.json(repository.read_quality_report().model_dump())

question = st.text_input("Ask a logistics question")
if st.button("Run Query") and question.strip():
    response = query_service.answer(question.strip())
    st.subheader("Status")
    st.write(response.status)
    if response.error:
        st.error(response.error)
    st.subheader("Generated SQL")
    st.code(response.sql or "", language="sql")
    st.subheader("Answer")
    st.write(response.answer)
    st.subheader("Rows")
    st.dataframe(pd.DataFrame(response.rows))
    st.subheader("Warnings")
    st.write(response.warnings)
