from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "CareerLens"
    app_version: str = "0.1.0"
    environment: str = "development"
    anthropic_api_key: str = ""
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    chroma_path: str = "data/chroma"
    llm_provider: Literal["gemini", "anthropic"] = "gemini"
    gemini_api_key: str = ""
    llm_model: str = ""  # empty = the provider's default model
    llm_timeout_seconds: float = 60.0

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
