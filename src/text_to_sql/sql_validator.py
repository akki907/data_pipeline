from __future__ import annotations

import re

import duckdb


DISALLOWED_PATTERNS = [
    r"\binsert\b",
    r"\bupdate\b",
    r"\bdelete\b",
    r"\bdrop\b",
    r"\balter\b",
    r"\bcreate\b",
    r"\battach\b",
    r"\bdetach\b",
    r"\bcopy\b",
    r"\bexport\b",
    r"\bimport\b",
    r"\bpragma\b",
    r"\bcall\b",
    r"\btransaction\b",
    r"\bset\b",
    r"\bread_csv\b",
    r"\bread_parquet\b",
    r"\bread_json\b",
    r"\bparquet_scan\b",
    r"\bcsv_scan\b",
    r"\bhttpfs\b",
    r"\binstall\b",
    r"\bload\b",
    r"\binformation_schema\b",
    r"\bsqlite_master\b",
    r"\bduckdb_tables\b",
]


class SqlValidationError(ValueError):
    pass


class SqlValidator:
    def sanitize(self, sql: str) -> str:
        text = sql.strip()
        text = re.sub(r"^```(?:sql)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)
        return text.strip()

    def validate(self, sql: str, connection: duckdb.DuckDBPyConnection) -> str:
        sanitized = self.sanitize(sql)
        if ";" in sanitized:
            raise SqlValidationError("Multiple statements are not allowed.")
        lowered = sanitized.lower()
        if not (lowered.startswith("select") or lowered.startswith("with")):
            raise SqlValidationError("Only SELECT or WITH queries are allowed.")
        for pattern in DISALLOWED_PATTERNS:
            if re.search(pattern, lowered):
                raise SqlValidationError("Unsafe SQL keyword detected.")
        try:
            connection.execute(f"EXPLAIN {sanitized}")
        except Exception as exc:  # noqa: BLE001
            raise SqlValidationError(str(exc)) from exc
        return sanitized
