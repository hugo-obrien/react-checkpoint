from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent  # backend/


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "savings-api"
    database_url: str = (
        "postgresql+psycopg://postgres:postgres@localhost:5432/savings_db"
    )
    jwt_secret: str = "dev-insecure-secret-change-me"
    jwt_algorithm: str = "HS256"
    jwt_expires_days: int = 7
    cookie_secure: bool = True
    cookie_samesite: str = "lax"
    cookie_name: str = "access_token"
    csrf_cookie_name: str = "csrf_token"
    admin_password: str = "admin123"
    cors_origins: list[str] = ["http://localhost:5173"]
    # Путь к собранному SPA (отдаётся FastAPI в docker). В dev не задано — фронт на Vite.
    spa_dist_dir: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
