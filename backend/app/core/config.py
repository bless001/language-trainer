from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_env: Literal["development", "test", "production"] = "development"
    app_host: str = "127.0.0.1"
    app_port: int = Field(default=8000, ge=1, le=65535)
    log_level: str = "INFO"
    offline_mode: bool = True
    store_raw_audio: bool = False
    enable_telemetry: bool = False
    database_url: str = "sqlite+aiosqlite:///./data/deutschflow.db"

    llm_provider: Literal["llama_cpp", "fake"] = "llama_cpp"
    llm_scheme: Literal["http", "https"] = "http"
    llm_host: str = "localhost"
    llm_port: int = Field(default=8080, ge=1, le=65535)
    llm_base_url: str = ""
    llm_model_name: str = "qwen3-30b-a3b-instruct-2507"
    llm_api_key: str = ""
    llm_context_size: int = Field(default=16_384, ge=1024)
    llm_max_output_tokens: int = Field(default=800, ge=64, le=8192)
    llm_temperature: float = Field(default=0.3, ge=0, le=2)
    llm_top_p: float = Field(default=0.9, gt=0, le=1)
    llm_timeout_seconds: float = Field(default=120, gt=0)
    llm_connect_timeout_seconds: float = Field(default=5, gt=0)
    llm_verify_ssl: bool = True

    frontend_origin: str = "http://localhost:5173"

    @field_validator("llm_host", "llm_model_name")
    @classmethod
    def must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("must not be blank")
        return value

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, value: str) -> str:
        value = value.strip()
        if not value.startswith("sqlite+aiosqlite:///"):
            raise ValueError("DATABASE_URL must use sqlite+aiosqlite for the local MVP")
        return value

    @field_validator("llm_base_url")
    @classmethod
    def validate_base_url(cls, value: str) -> str:
        value = value.strip().rstrip("/")
        if value and not value.startswith(("http://", "https://")):
            raise ValueError("LLM_BASE_URL must start with http:// or https://")
        return value

    @property
    def resolved_llm_base_url(self) -> str:
        if self.llm_base_url:
            return self.llm_base_url
        return f"{self.llm_scheme}://{self.llm_host}:{self.llm_port}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
