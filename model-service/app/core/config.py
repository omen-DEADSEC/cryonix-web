"""Settings read from environment variables (.env locally, AWS on the server)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    model_service_env: str = "local"
    model_dir: str = "app/ml/weights"
    aws_region: str = "ap-southeast-2"
    aws_s3_bucket: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
