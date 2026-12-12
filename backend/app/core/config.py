from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Application configuration loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR.parent / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "AI CareerMatch"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_PREFIX: str = "/api"

    # Security
    SECRET_KEY: str = "dev-secret-key-change-in-production-min-32-chars"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    PASSWORD_RESET_TOKEN_EXPIRE_MINUTES: int = 30

    # Database
    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'ai_careermatch.db').as_posix()}"

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    # Storage
    UPLOAD_DIR: str = str(BASE_DIR / "uploads")
    MAX_RESUME_SIZE_MB: int = 10

    # NLP & OCR
    TESSERACT_CMD: str = ""
    ENABLE_SEMANTIC_MODEL: bool = True
    SEMANTIC_MODEL_NAME: str = "all-MiniLM-L6-v2"
    SPACY_MODEL_NAME: str = "en_core_web_sm"

    # Job Discovery
    ENABLE_DEMO_JOB_PROVIDER: bool = True
    ENABLE_REMOTIVE_PROVIDER: bool = False
    ADZUNA_APP_ID: str = ""
    ADZUNA_APP_KEY: str = ""
    ADZUNA_COUNTRY: str = "us"
    GREENHOUSE_BOARD_TOKENS: str = ""

    # Automation
    ENABLE_SCHEDULER: bool = True
    JOB_DISCOVERY_INTERVAL_MINUTES: int = 360
    ALERT_DISPATCH_INTERVAL_MINUTES: int = 60
    REMINDER_CHECK_INTERVAL_MINUTES: int = 60

    # Email
    EMAIL_PROVIDER: str = "console"  # console | smtp | resend
    RESEND_API_KEY: str = ""
    EMAIL_FROM: str = "noreply@careermatch.dev"
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_USE_TLS: bool = True

    # Rate Limiting
    RATE_LIMIT_AUTH_PER_MINUTE: int = 20
    RATE_LIMIT_UPLOAD_PER_MINUTE: int = 30

    FRONTEND_URL: str = "http://localhost:5173"

    @property
    def cors_origins_list(self) -> List[str]:
        origins = [o.strip().rstrip("/") for o in self.CORS_ORIGINS.split(",") if o.strip()]
        frontend = (self.FRONTEND_URL or "").strip().rstrip("/")
        if frontend and frontend not in origins:
            origins.append(frontend)
        return origins

    @property
    def upload_path(self) -> Path:
        path = Path(self.UPLOAD_DIR)
        if not path.is_absolute():
            path = BASE_DIR / path
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def max_resume_bytes(self) -> int:
        return self.MAX_RESUME_SIZE_MB * 1024 * 1024

    @property
    def greenhouse_tokens_list(self) -> List[str]:
        return [t.strip() for t in self.GREENHOUSE_BOARD_TOKENS.split(",") if t.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
