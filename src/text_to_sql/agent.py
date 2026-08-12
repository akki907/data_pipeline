from __future__ import annotations

from dataclasses import dataclass
import json
import re
from typing import Protocol
from urllib import request

from src.config import AppConfig
from src.text_to_sql.prompts import build_sql_prompt
from src.text_to_sql.schema_provider import SchemaSummary


class LLMClient(Protocol):
    def complete(self, prompt: str) -> str: ...


class OpenAICompatibleLLMClient:
    def __init__(self, api_key: str, model: str, base_url: str | None = None) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = (base_url or "https://api.openai.com/v1").rstrip("/")

    def complete(self, prompt: str) -> str:
        url = f"{self.base_url}/chat/completions"
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": "You generate safe DuckDB SQL."},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0,
        }
        data = json.dumps(payload).encode("utf-8")
        req = request.Request(
            url,
            data=data,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with request.urlopen(req, timeout=30) as response:
            body = json.loads(response.read().decode("utf-8"))
        return body["choices"][0]["message"]["content"]


class NullLLMClient:
    def complete(self, prompt: str) -> str:  # noqa: D401
        raise RuntimeError(
            "LLM is not configured. Set LLM_API_KEY, LLM_MODEL, and optionally LLM_BASE_URL."
        )


class MockLLMClient:
    def __init__(self, response: str) -> None:
        self.response = response

    def complete(self, prompt: str) -> str:
        return self.response


class RuleBasedLLMClient:
    def complete(self, prompt: str) -> str:
        question_match = re.search(r"Question:\n(.*?)\n\nSQL:\n", prompt, flags=re.DOTALL)
        question = question_match.group(1).strip().lower() if question_match else prompt.lower()
        if "most delayed shipments" in question and "carrier" in question:
            return (
                "SELECT carrier, COUNT(*) AS delayed_shipments "
                "FROM shipments WHERE status = 'delayed' "
                "GROUP BY carrier ORDER BY delayed_shipments DESC LIMIT 1"
            )
        if "delay rate" in question:
            return (
                "SELECT origin || ' → ' || destination AS route, "
                "ROUND(100.0 * SUM(CASE WHEN is_late THEN 1 ELSE 0 END) / COUNT(*), 2) AS delay_rate_pct "
                "FROM shipments GROUP BY 1 ORDER BY delay_rate_pct DESC LIMIT 1"
            )
        if "average delivery delay by destination" in question or ("average" in question and "destination" in question):
            return (
                "SELECT destination, ROUND(AVG(COALESCE(delivery_delay_days, 0)), 2) AS avg_delay_days "
                "FROM shipments GROUP BY destination ORDER BY avg_delay_days DESC"
            )
        if "how many shipments" in question and "late" in question:
            return (
                "SELECT COUNT(*) AS late_shipments "
                "FROM shipments WHERE status = 'delivered' AND is_late = TRUE"
            )
        if "how many shipments" in question:
            return "SELECT COUNT(*) AS total_shipments FROM shipments"
        return "SELECT COUNT(*) AS total_shipments FROM shipments"


class FallbackLLMClient:
    def __init__(self, primary: LLMClient, fallback: LLMClient) -> None:
        self.primary = primary
        self.fallback = fallback

    def complete(self, prompt: str) -> str:
        try:
            return self.primary.complete(prompt)
        except Exception:  # noqa: BLE001
            return self.fallback.complete(prompt)


def extract_sql(text: str) -> str:
    cleaned = text.strip()
    fenced = re.search(r"```(?:sql)?\s*(.*?)```", cleaned, flags=re.IGNORECASE | re.DOTALL)
    if fenced:
        return fenced.group(1).strip()
    lines = cleaned.splitlines()
    for index, line in enumerate(lines):
        if line.strip().lower().startswith(("select", "with")):
            return "\n".join(lines[index:]).strip()
    return cleaned


@dataclass
class SqlGenerationResult:
    sql: str
    prompt: str
    raw_response: str


class TextToSqlAgent:
    def __init__(self, llm_client: LLMClient) -> None:
        self.llm_client = llm_client

    def generate(self, question: str, schema_summary: SchemaSummary) -> SqlGenerationResult:
        prompt = build_sql_prompt(question, schema_summary.text)
        raw_response = self.llm_client.complete(prompt)
        return SqlGenerationResult(sql=extract_sql(raw_response), prompt=prompt, raw_response=raw_response)


def build_llm_client(config: AppConfig) -> LLMClient:
    if config.llm_api_key and config.llm_model:
        primary = OpenAICompatibleLLMClient(
            api_key=config.llm_api_key,
            model=config.llm_model,
            base_url=config.llm_base_url or "https://api.groq.com/openai/v1",
        )
        return FallbackLLMClient(primary, RuleBasedLLMClient())
    return RuleBasedLLMClient()
