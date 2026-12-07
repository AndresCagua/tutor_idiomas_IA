from functools import lru_cache
from uuid import uuid4

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración del backend cargada desde variables de entorno."""

    app_name: str = "Tutor de inglés API"
    environment: str = "development"
    log_level: str = "INFO"
    database_url: str = "sqlite+aiosqlite:///./tutor.db"
    gemini_api_key: str = ""
    gemini_base_url: str = "https://generativelanguage.googleapis.com"
    gemini_model: str = "gemini-3.1-flash-lite"
    gemini_timeout_seconds: float = 10.0
    gemini_audio_timeout_seconds: float = 60.0
    gemini_max_retries: int = 1
    gemini_tts_model: str = ""
    gemini_tts_voice: str = "Kore"
    speech_max_seconds: int = 60
    speech_max_bytes: int = 10 * 1024 * 1024
    tts_provider: str = ""
    kokoro_language: str = "a"
    kokoro_voice: str = "af_heart"
    access_tokens: str = ""
    frontend_origins: str = "http://localhost:4321"
    instance_id: str = Field(default_factory=lambda: uuid4().hex)

    @field_validator("gemini_base_url")
    @classmethod
    def require_https(cls, value: str) -> str:
        if not value.lower().startswith("https://"):
            raise ValueError("gemini_base_url debe usar HTTPS.")
        return value.rstrip("/")

    model_config = SettingsConfigDict(
        env_prefix="TUTOR_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Devuelve una instancia cacheada para mantener una configuración consistente."""

    return Settings()
