from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import AppConfig
from src.database.repository import DuckDbRepository
from src.query.executor import QueryExecutor
from src.query.service import QueryService
from src.text_to_sql.agent import TextToSqlAgent, build_llm_client
from src.text_to_sql.schema_provider import SchemaProvider
from src.text_to_sql.sql_validator import SqlValidator


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python scripts/query.py <question>")
    question = " ".join(sys.argv[1:])
    config = AppConfig.from_env()
    repository = DuckDbRepository(config.database_path)
    service = QueryService(
        repository=repository,
        schema_provider=SchemaProvider(repository),
        agent=TextToSqlAgent(build_llm_client(config)),
        validator=SqlValidator(),
        executor=QueryExecutor(repository),
    )
    response = service.answer(question)
    print(response.model_dump_json(indent=2, exclude_none=True))


if __name__ == "__main__":
    main()

