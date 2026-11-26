from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)
    llm_provider: str = "gemini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-20b"
    llm_timeout_seconds: float = 60
    llm_temperature: float = 0.2
    llm_max_output_tokens: int = 5000
    max_html_bytes: int = 2_000_000
    fetch_timeout_seconds: float = 12
    max_redirects: int = 5
    max_pages: int = 4
    max_competitors: int = 5
    competitor_evidence_chars: int = 1800
    competitor_timeout_seconds: float = 10
    max_content_chars: int = 28_000
    cache_ttl_seconds: int = 300


@lru_cache
def get_settings() -> Settings:
    return Settings()
