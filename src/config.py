from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class AppConfig:
    project_root: Path
    raw_data_dir: Path
    processed_data_dir: Path
    sample_data_dir: Path
    database_path: Path
    quality_report_path: Path
    llm_api_key: str | None = None
    llm_model: str | None = None
    llm_base_url: str | None = None
    llm_provider: str = "groq"
    query_row_limit: int = 100

    @classmethod
    def from_env(cls) -> "AppConfig":
        root = _repo_root()
        raw_dir = Path(os.getenv("RAW_DATA_DIR", root / "data" / "raw"))
        processed_dir = Path(os.getenv("PROCESSED_DATA_DIR", root / "data" / "processed"))
        sample_dir = Path(os.getenv("SAMPLE_DATA_DIR", root / "data" / "sample"))
        db_path = Path(os.getenv("DATABASE_PATH", processed_dir / "analytics.duckdb"))
        quality_report_path = processed_dir / "quality_report.json"
        groq_api_key = os.getenv("GROQ_API_KEY") or None
        groq_model = os.getenv("GROQ_MODEL") or None
        groq_base_url = os.getenv("GROQ_BASE_URL") or None
        llm_api_key = os.getenv("LLM_API_KEY") or groq_api_key
        llm_model = os.getenv("LLM_MODEL") or groq_model or "openai/gpt-oss-20b"
        llm_base_url = os.getenv("LLM_BASE_URL") or groq_base_url or (
            "https://api.groq.com/openai/v1" if groq_api_key or str(llm_api_key or "").startswith("gsk_") else None
        )
        return cls(
            project_root=root,
            raw_data_dir=raw_dir,
            processed_data_dir=processed_dir,
            sample_data_dir=sample_dir,
            database_path=db_path,
            quality_report_path=quality_report_path,
            llm_api_key=llm_api_key,
            llm_model=llm_model,
            llm_base_url=llm_base_url,
        )

    def ensure_directories(self) -> None:
        self.raw_data_dir.mkdir(parents=True, exist_ok=True)
        self.processed_data_dir.mkdir(parents=True, exist_ok=True)
        self.sample_data_dir.mkdir(parents=True, exist_ok=True)
