import json
import logging
from contextvars import ContextVar, Token
from datetime import UTC, datetime
from typing import Any

correlation_id_context: ContextVar[str] = ContextVar("correlation_id", default="none")

_STRUCTURED_FIELDS = (
    "event",
    "error_code",
    "audio_duration_ms",
    "vad_end_detection_ms",
    "asr_latency_ms",
    "llm_first_token_ms",
    "llm_total_latency_ms",
    "tts_first_audio_ms",
    "tts_total_latency_ms",
    "end_to_end_latency_ms",
)


class LocalJsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "correlation_id": correlation_id_context.get(),
        }
        for field in _STRUCTURED_FIELDS:
            value = getattr(record, field, None)
            if value is not None:
                payload[field] = value
        if record.exc_info:
            payload["exception"] = record.exc_info[0].__name__ if record.exc_info[0] else "Error"
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(level: str, structured: bool = True) -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(
        LocalJsonFormatter()
        if structured
        else logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    )
    logging.basicConfig(level=level.upper(), handlers=[handler], force=True)


def bind_correlation_id(correlation_id: str) -> Token[str]:
    return correlation_id_context.set(correlation_id)


def reset_correlation_id(token: Token[str]) -> None:
    correlation_id_context.reset(token)


def current_correlation_id() -> str:
    return correlation_id_context.get()
