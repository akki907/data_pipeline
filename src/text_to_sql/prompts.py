from __future__ import annotations


SYSTEM_INSTRUCTIONS = """You are a careful analytics assistant.
Return only a single DuckDB SQL query.
Use only read-only statements.
Prefer explicit column names.
Never use semicolons.
Limit to 100 rows unless the question is clearly an aggregate.
"""


def build_sql_prompt(question: str, schema_summary: str) -> str:
    return f"""{SYSTEM_INSTRUCTIONS}

Schema:
{schema_summary}

Question:
{question}

SQL:
"""

