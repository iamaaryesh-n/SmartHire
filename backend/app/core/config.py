from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")

    app_env: str = "dev"
    cors_origins: list[str] = ["http://localhost:5173"]
    database_url: str = "sqlite:///./smarthire.db"
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    llm_provider: str = "gemini"
    gemini_api_key: str = ""
    groq_api_key: str = ""
    upload_dir: str = "./uploads"
    max_upload_bytes: int = 5 * 1024 * 1024
    max_pdf_pages: int = 10
    max_resume_chars: int = 50000
    gemini_model: str = "gemini-3.5-flash-lite"
    groq_model: str = "llama-3.3-70b-versatile"
    llm_timeout_seconds: int = 60
    llm_max_attempts: int = 3
    llm_retry_backoff: float = 2.0
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    weight_semantic: float = 0.4
    weight_skills: float = 0.4
    weight_experience: float = 0.2
    rate_limit_window_seconds: int = 60
    rate_limit_auth: int = 10
    rate_limit_upload: int = 30
    rate_limit_llm: int = 10
    reference_date: str = ""  # ISO date; empty means today. Pinned in evaluation for reproducibility.
    redact_pii: bool = True
    summary_top_n: int = 5
    client_ip_header: str = ""
    allow_registration: bool = True

    @field_validator("database_url")
    @classmethod
    def _driver(cls, v: str) -> str:
        return v.replace("postgresql://", "postgresql+psycopg://", 1)

    @field_validator("jwt_secret")
    @classmethod
    def _strong_secret(cls, v: str) -> str:
        if len(v) < 32:
            raise ValueError("JWT_SECRET must be at least 32 characters")
        return v


@lru_cache
def get_settings() -> Settings:
    return Settings()
