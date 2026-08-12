from __future__ import annotations

from pathlib import Path

import duckdb


def get_connection(database_path: Path) -> duckdb.DuckDBPyConnection:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(database_path))

