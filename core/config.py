from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    qwen_api_key: str
    app_env: str = "development"
    log_level: str = "INFO"

    class Config:
        env_file = ".env"


@lru_cache
def get_settings() -> Settings:
    return Settings()