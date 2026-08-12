from __future__ import annotations

from fastapi import APIRouter, Depends

from src.config import AppConfig
from src.database.repository import DuckDbRepository
from src.ingestion.service import IngestionService
from src.query.service import QueryRequest, QueryResponse, QueryService


router = APIRouter()


def get_config() -> AppConfig:
    return AppConfig.from_env()


def get_repository(config: AppConfig = Depends(get_config)) -> DuckDbRepository:
    config.ensure_directories()
    return DuckDbRepository(config.database_path)


def get_ingestion_service(
    config: AppConfig = Depends(get_config),
    repository: DuckDbRepository = Depends(get_repository),
) -> IngestionService:
    return IngestionService(config, repository)


def get_query_service(
    config: AppConfig = Depends(get_config),
    repository: DuckDbRepository = Depends(get_repository),
) -> QueryService:
    from src.query.executor import QueryExecutor
    from src.text_to_sql.agent import TextToSqlAgent, build_llm_client
    from src.text_to_sql.schema_provider import SchemaProvider
    from src.text_to_sql.sql_validator import SqlValidator

    return QueryService(
        repository=repository,
        schema_provider=SchemaProvider(repository),
        agent=TextToSqlAgent(build_llm_client(config)),
        validator=SqlValidator(),
        executor=QueryExecutor(repository),
    )


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/ingest")
def ingest(service: IngestionService = Depends(get_ingestion_service)) -> dict[str, object]:
    outcome = service.ingest()
    return {
        "rows_accepted": outcome.quality_report.rows_accepted,
        "rows_processed": outcome.quality_report.rows_processed,
        "quality_report": outcome.quality_report.model_dump(),
        "warnings": outcome.warnings,
    }


@router.get("/quality-report")
def quality_report(repository: DuckDbRepository = Depends(get_repository)) -> dict[str, object]:
    return repository.read_quality_report().model_dump()


@router.post("/query", response_model=QueryResponse)
def query(
    request: QueryRequest,
    service: QueryService = Depends(get_query_service),
) -> QueryResponse:
    return service.answer(request.question)

