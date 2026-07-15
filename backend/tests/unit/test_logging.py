import json
import logging

from app.core.logging import LocalJsonFormatter, bind_correlation_id, reset_correlation_id


def test_structured_logging_includes_correlation_and_metrics_without_transcript() -> None:
    token = bind_correlation_id("turn-123")
    try:
        record = logging.LogRecord(
            "app.test",
            logging.INFO,
            __file__,
            1,
            "turn complete",
            (),
            None,
        )
        record.event = "turn_metrics"
        record.asr_latency_ms = 12
        payload = json.loads(LocalJsonFormatter().format(record))
    finally:
        reset_correlation_id(token)

    assert payload["correlation_id"] == "turn-123"
    assert payload["event"] == "turn_metrics"
    assert payload["asr_latency_ms"] == 12
    assert "transcript" not in payload
