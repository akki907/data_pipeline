from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable
import pandas as pd


@dataclass(frozen=True)
class RawCsv:
    path: Path
    dataframe: pd.DataFrame


def discover_csv_files(root: Path) -> list[Path]:
    if not root.exists():
        return []
    return sorted(path for path in root.rglob("*.csv") if path.is_file())


def load_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(
        path,
        dtype=str,
        keep_default_na=False,
        na_values=[],
        on_bad_lines="error",
    )


def load_csv_files(paths: Iterable[Path]) -> list[RawCsv]:
    bundles: list[RawCsv] = []
    for path in paths:
        bundles.append(RawCsv(path=path, dataframe=load_csv(path)))
    return bundles

