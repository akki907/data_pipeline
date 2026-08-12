from pathlib import Path

from src.config import AppConfig
from src.database.repository import DuckDbRepository
from src.ingestion.service import IngestionService
from src.query.executor import QueryExecutor
from src.query.service import QueryService
from src.text_to_sql.agent import MockLLMClient, TextToSqlAgent
from src.text_to_sql.schema_provider import SchemaProvider
from src.text_to_sql.sql_validator import SqlValidator
from scripts.generate_sample_data import generate_dataset


def test_query_service_returns_human_readable_answer(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    processed_dir = tmp_path / "processed"
    sample_dir = tmp_path / "sample"
    db_path = processed_dir / "analytics.duckdb"
    config = AppConfig(
        project_root=tmp_path,
        raw_data_dir=raw_dir,
        processed_data_dir=processed_dir,
        sample_data_dir=sample_dir,
        database_path=db_path,
        quality_report_path=processed_dir / "quality_report.json",
    )
    generate_dataset(raw_dir, seed=11, rows=150)
    repository = DuckDbRepository(db_path)
    IngestionService(config, repository).ingest()

    service = QueryService(
        repository=repository,
        schema_provider=SchemaProvider(repository),
        agent=TextToSqlAgent(
            MockLLMClient(
                "SELECT carrier, COUNT(*) AS delayed_shipments "
                "FROM shipments WHERE status = 'delayed' "
                "GROUP BY carrier ORDER BY delayed_shipments DESC LIMIT 1"
            )
        ),
        validator=SqlValidator(),
        executor=QueryExecutor(repository),
    )
    response = service.answer("Which carrier had the most delayed shipments?")
    assert response.status == "success"
    assert response.row_count == 1
    assert response.rows[0]["carrier"]
    assert "Result for" in response.answer or "Found" in response.answer

