from pathlib import Path

from src.config import AppConfig
from src.database.repository import DuckDbRepository
from src.ingestion.service import IngestionService
from scripts.generate_sample_data import generate_dataset


def test_ingestion_is_idempotent_and_reports_duplicates(tmp_path: Path) -> None:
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
    generate_dataset(raw_dir, seed=7, rows=200)
    repository = DuckDbRepository(db_path)
    service = IngestionService(config, repository)

    first = service.ingest()
    second = service.ingest()

    assert first.quality_report.duplicates > 0
    assert first.quality_report.rows_accepted == second.quality_report.rows_accepted
    row_count = repository.connection.execute("SELECT COUNT(*) FROM shipments").fetchone()[0]
    distinct_count = repository.connection.execute("SELECT COUNT(DISTINCT shipment_id) FROM shipments").fetchone()[0]
    assert row_count == distinct_count
    assert row_count == first.quality_report.rows_accepted

