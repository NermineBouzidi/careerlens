from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "CareerLens"
    app_version: str = "0.1.0"
    environment: str = "development"
    anthropic_api_key: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    chroma_path: str = "data/chroma"


@lru_cache
def get_settings() -> Settings:
    return Settings()
