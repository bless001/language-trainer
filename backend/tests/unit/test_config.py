import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_base_url_override_takes_precedence() -> None:
    settings = Settings(
        _env_file=None,
        llm_scheme="https",
        llm_host="ignored.local",
        llm_port=9999,
        llm_base_url="http://localhost:8080/",
    )

    assert settings.resolved_llm_base_url == "http://localhost:8080"


def test_base_url_is_constructed_when_override_is_empty() -> None:
    settings = Settings(
        _env_file=None,
        llm_scheme="https",
        llm_host="qwen.local",
        llm_port=8443,
        llm_base_url="",
    )

    assert settings.resolved_llm_base_url == "https://qwen.local:8443"


def test_invalid_base_url_has_actionable_validation_error() -> None:
    with pytest.raises(ValidationError, match="must start with http:// or https://"):
        Settings(_env_file=None, llm_base_url="localhost:8080")
