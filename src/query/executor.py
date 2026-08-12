from __future__ import annotations

import pandas as pd

from src.database.repository import DuckDbRepository


class QueryExecutor:
    def __init__(self, repository: DuckDbRepository) -> None:
        self.repository = repository

    def execute(self, sql: str) -> pd.DataFrame:
        return self.repository.fetch_dataframe(sql)

