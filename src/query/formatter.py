from __future__ import annotations

import pandas as pd


def format_answer(question: str, dataframe: pd.DataFrame) -> str:
    if dataframe.empty:
        return f"No rows matched the question: {question}"
    if len(dataframe) == 1 and len(dataframe.columns) <= 4:
        row = dataframe.iloc[0].to_dict()
        parts = [f"{key}={value}" for key, value in row.items()]
        return f"Result for '{question}': " + ", ".join(parts)
    preview = dataframe.head(5).to_dict(orient="records")
    return f"Found {len(dataframe)} rows for '{question}'. Preview: {preview}"

