from __future__ import annotations

from dataclasses import dataclass
import json

from pydantic import BaseModel, Field

from src.database.repository import DuckDbRepository
from src.query.executor import QueryExecutor
from src.query.formatter import format_answer
from src.text_to_sql.agent import TextToSqlAgent
from src.text_to_sql.schema_provider import SchemaProvider
from src.text_to_sql.sql_validator import SqlValidationError, SqlValidator


class QueryRequest(BaseModel):
    question: str = Field(min_length=1)


class QueryResponse(BaseModel):
    question: str
    sql: str
    answer: str
    rows: list[dict]
    row_count: int
    warnings: list[str] = Field(default_factory=list)
    status: str
    raw_llm_response: str | None = None
    prompt: str | None = None
    error: str | None = None


@dataclass
class QueryService:
    repository: DuckDbRepository
    schema_provider: SchemaProvider
    agent: TextToSqlAgent
    validator: SqlValidator
    executor: QueryExecutor

    def answer(self, question: str) -> QueryResponse:
        warnings: list[str] = []
        try:
            schema_summary = self.schema_provider.build_summary()
            generation = self.agent.generate(question, schema_summary)
        except Exception as exc:  # noqa: BLE001
            return QueryResponse(
                question=question,
                sql="",
                answer="",
                rows=[],
                row_count=0,
                warnings=warnings,
                status="configuration_error",
                error=str(exc),
            )
        try:
            sql = self.validator.validate(generation.sql, self.repository.connection)
            dataframe = self.executor.execute(sql)
            answer = format_answer(question, dataframe)
            rows = json.loads(dataframe.to_json(orient="records", date_format="iso")) if not dataframe.empty else []
            return QueryResponse(
                question=question,
                sql=sql,
                answer=answer,
                rows=rows,
                row_count=len(dataframe),
                warnings=warnings,
                status="success",
                raw_llm_response=generation.raw_response,
                prompt=generation.prompt,
            )
        except SqlValidationError as exc:
            return QueryResponse(
                question=question,
                sql=generation.sql,
                answer="",
                rows=[],
                row_count=0,
                warnings=warnings,
                status="validation_error",
                raw_llm_response=generation.raw_response,
                prompt=generation.prompt,
                error=str(exc),
            )
        except Exception as exc:  # noqa: BLE001
            return QueryResponse(
                question=question,
                sql=generation.sql,
                answer="",
                rows=[],
                row_count=0,
                warnings=warnings,
                status="execution_error",
                raw_llm_response=generation.raw_response,
                prompt=generation.prompt,
                error=str(exc),
            )
