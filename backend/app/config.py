from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://bigdeal:bigdeal@db:5432/bigdeal"
    REDIS_URL: str = "redis://redis:6379/0"
    SMTP_HOST: str = "mailhog"
    SMTP_PORT: int = 1025
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = "noreply@bigdeal.local"
    SCRAPING_INTERVAL_HOURS: int = 24
    SECRET_KEY: str = "dev-secret-key-change-in-production-a1b2c3d4e5f6"
    CORS_ORIGINS: list[str] = ["http://localhost:5173"]
    BGG_API_TOKEN: str = ""

    model_config = {"env_prefix": "BIGDEAL_", "env_file": ".env", "extra": "ignore"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
