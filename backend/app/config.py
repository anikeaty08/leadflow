"""Runtime settings. Every secret comes from the environment (or a local .env), never code."""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(ROOT / ".env", ROOT / "backend" / ".env"), extra="ignore"
    )

    openai_api_key: str = ""
    llm_model: str = "gpt-5.6-luna"
    llm_model_alt: str = "gpt-5.4-mini"
    llm_timeout_s: float = 30
    llm_max_attempts: int = 3
    prompt_version: str = "v2"
    # set to "off" to force the deterministic heuristic extractor (tests / no key)
    llm_mode: str = "on"

    database_url: str = "sqlite:///./leadflow.db"

    delivery_mode: str = "log"  # log | real
    max_automated_messages: int = 3
    telegram_bot_token: str = ""

    google_client_id: str = ""
    google_client_secret: str = ""
    google_refresh_token: str = ""
    google_calendar_id: str = "primary"
    booking_tz: str = "Asia/Kolkata"

    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "https://cloud.langfuse.com"

    webhook_shared_secret: str = "change-me"
    frontend_origin: str = "http://localhost:3000"

    # scoring policy (documented in docs/scoring-rubric.md)
    hot_threshold: int = 70
    warm_threshold: int = 40
    hot_margin: int = 5           # within this of hot -> never cold, goes hot/human
    min_confidence: float = 0.6   # below -> human review
    clarify_timeout_h: int = 24


@lru_cache
def get_settings() -> Settings:
    return Settings()
