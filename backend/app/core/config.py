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
    structured_logging: bool = True
    log_transcripts: bool = False
    offline_mode: bool = True
    store_raw_audio: bool = False
    audio_retention_minutes: int = Field(default=0, ge=0, le=1440)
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

    asr_provider: Literal["faster_whisper", "fake"] = "faster_whisper"
    asr_model: str = "turbo"
    asr_device: Literal["cuda", "cpu", "auto"] = "cuda"
    asr_compute_type: str = "float16"
    asr_allowed_languages: str = "en,de"
    asr_timeout_seconds: float = Field(default=60, gt=0)

    vad_provider: Literal["silero", "fake"] = "silero"
    vad_threshold: float = Field(default=0.55, gt=0, lt=1)
    vad_min_speech_ms: int = Field(default=250, ge=0, le=10_000)
    vad_min_silence_ms: int = Field(default=700, ge=100, le=10_000)
    vad_max_utterance_seconds: float = Field(default=45, gt=0, le=120)
    audio_idle_timeout_seconds: float = Field(default=15, gt=0, le=120)

    tts_provider: Literal["piper", "fake"] = "piper"
    tts_model_path: str = "./models/piper/de_DE-thorsten-high.onnx"
    tts_config_path: str = "./models/piper/de_DE-thorsten-high.onnx.json"
    tts_language: Literal["de-DE"] = "de-DE"
    tts_speaking_rate: float = Field(default=0.92, ge=0.6, le=1.4)
    tts_use_cuda: bool = False
    tts_timeout_seconds: float = Field(default=60, gt=0, le=300)
    tts_model_sha256: str = ""
    tts_config_sha256: str = ""
    tts_binary_chunk_size: int = Field(default=65_536, ge=4096, le=1_048_576)

    frontend_origin: str = "http://localhost:5173"

    @field_validator(
        "llm_host",
        "llm_model_name",
        "asr_model",
        "asr_compute_type",
        "tts_model_path",
        "tts_config_path",
    )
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

    @property
    def allowed_asr_languages(self) -> frozenset[str]:
        return frozenset(
            language.strip().lower()
            for language in self.asr_allowed_languages.split(",")
            if language.strip()
        )

    @field_validator("asr_allowed_languages")
    @classmethod
    def validate_asr_languages(cls, value: str) -> str:
        languages = [language.strip().lower() for language in value.split(",")]
        if not languages or any(not language for language in languages):
            raise ValueError("ASR_ALLOWED_LANGUAGES must be a comma-separated list")
        unsupported = set(languages) - {"en", "de"}
        if unsupported:
            raise ValueError("ASR_ALLOWED_LANGUAGES currently supports only en and de")
        return ",".join(dict.fromkeys(languages))

    @field_validator("tts_model_sha256", "tts_config_sha256")
    @classmethod
    def validate_sha256(cls, value: str) -> str:
        digest = value.strip().lower()
        if digest and (len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest)):
            raise ValueError("model checksums must be 64 hexadecimal SHA-256 characters")
        return digest


@lru_cache
def get_settings() -> Settings:
    return Settings()
