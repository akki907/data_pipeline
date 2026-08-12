from pathlib import Path

from fastapi.testclient import TestClient

from src.api.main import app
from src.api import routes
from src.config import AppConfig
from src.database.repository import DuckDbRepository
from src.ingestion.service import IngestionService
from src.query.executor import QueryExecutor
from src.query.service import QueryService
from src.text_to_sql.agent import MockLLMClient, TextToSqlAgent
from src.text_to_sql.schema_provider import SchemaProvider
from src.text_to_sql.sql_validator import SqlValidator
from scripts.generate_sample_data import generate_dataset


def test_fastapi_endpoints_work(tmp_path: Path, monkeypatch) -> None:
    raw_dir = tmp_path / "raw"
    processed_dir = tmp_path / "processed"
    sample_dir = tmp_path / "sample"
    db_path = processed_dir / "analytics.duckdb"
    monkeypatch.setenv("RAW_DATA_DIR", str(raw_dir))
    monkeypatch.setenv("PROCESSED_DATA_DIR", str(processed_dir))
    monkeypatch.setenv("SAMPLE_DATA_DIR", str(sample_dir))
    monkeypatch.setenv("DATABASE_PATH", str(db_path))

    config = AppConfig.from_env()
    generate_dataset(raw_dir, seed=3, rows=120)
    repository = DuckDbRepository(db_path)
    IngestionService(config, repository).ingest()

    query_service = QueryService(
        repository=repository,
        schema_provider=SchemaProvider(repository),
        agent=TextToSqlAgent(MockLLMClient("SELECT COUNT(*) AS total_rows FROM shipments")),
        validator=SqlValidator(),
        executor=QueryExecutor(repository),
    )

    app.dependency_overrides[routes.get_query_service] = lambda: query_service
    client = TestClient(app)
    try:
        health = client.get("/health")
        assert health.status_code == 200

        report = client.get("/quality-report")
        assert report.status_code == 200
        assert report.json()["rows_accepted"] > 0

        response = client.post("/query", json={"question": "How many shipments are there?"})
        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] == "success"
        assert payload["row_count"] == 1
        assert payload["rows"][0]["total_rows"] > 0
    finally:
        app.dependency_overrides.clear()

