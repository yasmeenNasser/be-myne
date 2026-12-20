# App settings, loaded from environment variables (and the local .env file).
# Anything that needs config (e.g. app/ai/llm.py) calls get_settings().
# Secrets live only in .env, never in code. See .env.example for the full list.

from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed settings. Field names map to env vars, e.g. openai_api_key <- OPENAI_API_KEY."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # SecretStr hides the value when printed or logged ("**********"),
    # so the key can't leak into logs by accident.
    openai_api_key: SecretStr
    # Models to try, in order. If one fails (e.g. retired or overloaded), the next is used.
    # In .env this is written as a JSON list: OPENAI_MODELS=["gpt-5.4-mini", "gpt-4.1-mini"]
    # min_length=1 makes the app fail at startup if the list is empty.
    openai_models: list[str] = Field(
        default=["gpt-5.4-mini", "gpt-4.1-mini", "gpt-5.4-nano"], min_length=1
    )
    openai_timeout_seconds: float = 30.0
    # Browser origins (scheme + host + port) allowed to call this API.
    # Default is the Vite dev server. In .env: CORS_ORIGINS=["http://localhost:5173"]
    cors_origins: list[str] = ["http://localhost:5173"]


# lru_cache makes this run once: the .env file is read on first use,
# then every caller gets the same Settings object.
@lru_cache
def get_settings() -> Settings:
    return Settings()
