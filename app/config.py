from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    database_url: str = "sqlite+aiosqlite:///./data/geo_api.db"
    llm_model: str = "deepseek"
    llm_model_name: str = "deepseek-chat"
    llm_base_url: str = "https://api.deepseek.com/v1"
    llm_api_key: str = ""
    llm_max_tokens: int = 4096
    rules_dir: str = "./rules"
    api_rate_limit: int = 60
    data_dir: str = "./data"


settings = Settings()
