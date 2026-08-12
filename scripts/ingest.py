from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import AppConfig
from src.database.repository import DuckDbRepository
from src.ingestion.service import IngestionService


def main() -> None:
    config = AppConfig.from_env()
    repository = DuckDbRepository(config.database_path)
    outcome = IngestionService(config, repository).ingest()
    print(outcome.quality_report.model_dump_json(indent=2))


if __name__ == "__main__":
    main()

