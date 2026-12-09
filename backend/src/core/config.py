###D:\KLTN\KLTN\backend\src\core\config.py
from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
)
from pydantic import Field
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # Neon writes secrets at the repo root. Read them only in the backend;
        # explicit process env (Docker/Render) keeps highest precedence.
        env_file=(
            BACKEND_DIR / ".env",
            PROJECT_DIR / ".env.local",
            BACKEND_DIR / ".env.local",
        ),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    WEBSITE_NAME: str = (
        "Hệ thống dự báo nhu cầu nguyên liệu "
        "Milano Coffee"
    )

    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_USER: str = "postgres"
    DB_PASSWORD: str
    DB_NAME: str = "milano_coffee"

    DATABASE_URL: str | None = None
    DATABASE_URL_UNPOOLED: str | None = None

    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    CORS_ORIGINS: str = "http://localhost:5173"
    FORECAST_MAX_WORKERS: int = Field(default=1, ge=1, le=4)
    DB_POOL_SIZE: int = Field(default=2, ge=1)
    DB_MAX_OVERFLOW: int = Field(default=0, ge=0)
    DB_POOL_TIMEOUT: int = Field(default=30, ge=1)

    # Tài khoản email dùng để gửi OTP.
    SMTP_HOST: str
    SMTP_PORT: int = 465
    SMTP_USERNAME: str
    SMTP_PASSWORD: str
    SMTP_FROM_EMAIL: str

    @property
    def database_url(self) -> str:
        if self.DATABASE_URL:
            return self.DATABASE_URL

        return (
            "postgresql+psycopg://"
            f"{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}"
            f"/{self.DB_NAME}"
        )

    @property
    def cors_origins(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.CORS_ORIGINS.split(",")
            if origin.strip()
        ]


settings = Settings()
