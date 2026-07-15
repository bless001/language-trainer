import asyncio
from collections.abc import Iterator
from contextlib import contextmanager
from typing import cast

from fastapi.testclient import TestClient
from starlette.testclient import WebSocketTestSession

from app.core.config import Settings
from app.main import create_app
from app.providers.asr.base import AsrProvider, TranscriptionResult
from app.providers.asr.fake import FakeAsrProvider
from app.providers.llm.base import ProviderReadiness
from app.providers.llm.fake import FakeTutorModel
from app.providers.tts.base import SynthesizedAudio, TtsProvider
from app.providers.tts.fake import FakeTtsProvider
from app.providers.vad.fake import FakeVadProvider
from tests.fixtures.audio import pcm16_silence, pcm16_sine


def settings(audio_idle_timeout_seconds: float = 0.2, asr_timeout_seconds: float = 60) -> Settings:
    return Settings(
        _env_file=None,
        app_env="test",
        database_url="sqlite+aiosqlite:///:memory:",
        vad_min_speech_ms=64,
        vad_min_silence_ms=100,
        audio_idle_timeout_seconds=audio_idle_timeout_seconds,
        asr_timeout_seconds=asr_timeout_seconds,
    )


@contextmanager
def speech_socket(
    *,
    active_settings: Settings | None = None,
    asr: AsrProvider | None = None,
    tts: TtsProvider | None = None,
) -> Iterator[tuple[TestClient, WebSocketTestSession, str]]:
    app = create_app(
        active_settings or settings(),
        FakeTutorModel(),
        asr or FakeAsrProvider(),
        FakeVadProvider(),
        tts or FakeTtsProvider(),
    )
    with TestClient(app) as client:
        created = client.post("/api/v1/sessions", json={"mode": "conversation"})
        session_id = created.json()["id"]
        with client.websocket_connect(f"/api/v1/conversation/{session_id}") as websocket:
            yield client, websocket, session_id


def event(websocket: WebSocketTestSession) -> dict[str, object]:
    return cast(dict[str, object], websocket.receive_json())


def start(websocket: WebSocketTestSession, language_hint: str | None = None) -> None:
    websocket.send_json(
        {
            "type": "start_utterance",
            "sample_rate": 16000,
            "channels": 1,
            "format": "pcm_s16le",
            "language_hint": language_hint,
        }
    )


def expect_audio_reply(
    websocket: WebSocketTestSession, sentence_count: int = 3
) -> dict[str, object]:
    assert event(websocket)["state"] == "synthesizing"
    assert event(websocket)["state"] == "speaking"
    for index in range(sentence_count):
        audio_start = event(websocket)
        assert audio_start["type"] == "audio_start"
        assert audio_start["content_type"] == "audio/wav"
        assert audio_start["chunk_index"] == index
        assert websocket.receive_bytes().startswith(b"RIFF")
        assert event(websocket) == {"type": "audio_end", "chunk_index": index}
    diagnostics = event(websocket)
    assert diagnostics["type"] == "diagnostics"
    assert diagnostics["sample_rate"] == 16_000
    assert diagnostics["last_language"] in {"en", "de"}
    assert isinstance(diagnostics["correlation_id"], str)
    assert event(websocket)["state"] == "idle"
    return diagnostics


def test_push_to_talk_orders_transcript_tutor_response_and_persists_language() -> None:
    with speech_socket() as (client, websocket, session_id):
        assert event(websocket) == {"type": "state", "state": "idle"}
        websocket.send_json(
            {
                "type": "update_session",
                "mode": "conversation",
                "scenario": "doctor",
                "cefr_level": "B1",
                "speaking_rate": 1.15,
            }
        )
        start(websocket, "de")
        assert event(websocket)["state"] == "listening"
        websocket.send_bytes(pcm16_sine(64))
        websocket.send_json({"type": "end_utterance"})

        assert event(websocket)["state"] == "transcribing"
        transcript = event(websocket)
        assert transcript["type"] == "transcript_final"
        assert transcript["text"] == "Wie kann ich einen Termin machen?"
        assert transcript["language"] == "de"
        assert event(websocket)["state"] == "thinking"
        response = event(websocket)
        assert response["type"] == "tutor_response"
        assert response["turn_id"]
        payload = response["payload"]
        assert isinstance(payload, dict)
        assert payload["german"] == "Ich wohne seit zwei Jahren hier."
        diagnostics = expect_audio_reply(websocket)
        latencies = diagnostics["latencies"]
        assert isinstance(latencies, dict)
        assert latencies["end_to_end_latency_ms"] >= 0

        turns = client.get(f"/api/v1/sessions/{session_id}/turns").json()
        assert turns[0]["input_language"] == "de"
        assert turns[0]["transcript"] == "Wie kann ich einen Termin machen?"
        assert turns[0]["latency_asr_ms"] is not None
        assert turns[1]["latency_tts_first_byte_ms"] is not None


def test_silence_returns_recoverable_no_speech_error() -> None:
    with speech_socket() as (_, websocket, _session_id):
        event(websocket)
        start(websocket)
        event(websocket)
        websocket.send_bytes(pcm16_silence(100))
        websocket.send_json({"type": "end_utterance"})

        assert event(websocket)["state"] == "error"
        error = event(websocket)
        assert error["code"] == "NO_SPEECH_DETECTED"
        assert error["recoverable"] is True
        assert isinstance(error["correlation_id"], str)
        assert event(websocket)["state"] == "idle"


def test_vad_automatically_completes_after_speech_and_silence() -> None:
    with speech_socket() as (_, websocket, _session_id):
        event(websocket)
        start(websocket)
        event(websocket)
        websocket.send_bytes(pcm16_sine(64))
        websocket.send_bytes(pcm16_silence(100))

        assert event(websocket)["state"] == "transcribing"
        assert event(websocket)["type"] == "transcript_final"
        assert event(websocket)["state"] == "thinking"
        assert event(websocket)["type"] == "tutor_response"
        expect_audio_reply(websocket)


def test_listening_timeout_returns_to_idle() -> None:
    with speech_socket(active_settings=settings(audio_idle_timeout_seconds=0.05)) as (
        _,
        websocket,
        _session_id,
    ):
        event(websocket)
        start(websocket)
        assert event(websocket)["state"] == "listening"
        assert event(websocket)["state"] == "error"
        assert event(websocket)["code"] == "NO_SPEECH_DETECTED"
        assert event(websocket)["state"] == "idle"


class SlowAsrProvider(AsrProvider):
    async def transcribe_pcm16(
        self, audio: bytes, sample_rate: int, language_hint: str | None = None
    ) -> TranscriptionResult:
        _ = (audio, sample_rate, language_hint)
        await asyncio.sleep(10)
        return TranscriptionResult(text="too late", language="en")

    async def check_readiness(self) -> ProviderReadiness:
        return ProviderReadiness(ready=True)


class SlowTtsProvider(TtsProvider):
    async def synthesize(self, text: str, speaking_rate: float) -> SynthesizedAudio:
        _ = (text, speaking_rate)
        await asyncio.sleep(10)
        return SynthesizedAudio(b"RIFF", "audio/wav", 16_000)

    async def check_readiness(self) -> ProviderReadiness:
        return ProviderReadiness(ready=True)


def test_cancel_response_interrupts_active_transcription() -> None:
    with speech_socket(asr=SlowAsrProvider()) as (_, websocket, _session_id):
        event(websocket)
        start(websocket)
        event(websocket)
        websocket.send_bytes(pcm16_sine(64))
        websocket.send_json({"type": "end_utterance"})
        assert event(websocket)["state"] == "transcribing"
        websocket.send_json({"type": "cancel_response"})
        assert event(websocket)["state"] == "cancelled"
        assert event(websocket)["state"] == "idle"


def test_asr_timeout_returns_a_recoverable_error() -> None:
    with speech_socket(
        active_settings=settings(asr_timeout_seconds=0.05), asr=SlowAsrProvider()
    ) as (_, websocket, _session_id):
        event(websocket)
        start(websocket)
        event(websocket)
        websocket.send_bytes(pcm16_sine(64))
        websocket.send_json({"type": "end_utterance"})
        assert event(websocket)["state"] == "transcribing"
        assert event(websocket)["state"] == "error"
        assert event(websocket)["code"] == "ASR_FAILED"
        assert event(websocket)["state"] == "idle"


def test_cancel_response_interrupts_active_synthesis() -> None:
    with speech_socket(tts=SlowTtsProvider()) as (_, websocket, _session_id):
        event(websocket)
        start(websocket)
        event(websocket)
        websocket.send_bytes(pcm16_sine(64))
        websocket.send_json({"type": "end_utterance"})
        assert event(websocket)["state"] == "transcribing"
        assert event(websocket)["type"] == "transcript_final"
        assert event(websocket)["state"] == "thinking"
        assert event(websocket)["type"] == "tutor_response"
        assert event(websocket)["state"] == "synthesizing"
        websocket.send_json({"type": "cancel_response"})
        assert event(websocket)["state"] == "cancelled"
        assert event(websocket)["state"] == "idle"


def test_starting_a_new_utterance_barges_in_on_active_synthesis() -> None:
    with speech_socket(tts=SlowTtsProvider()) as (_, websocket, _session_id):
        event(websocket)
        start(websocket)
        event(websocket)
        websocket.send_bytes(pcm16_sine(64))
        websocket.send_json({"type": "end_utterance"})
        assert event(websocket)["state"] == "transcribing"
        assert event(websocket)["type"] == "transcript_final"
        assert event(websocket)["state"] == "thinking"
        assert event(websocket)["type"] == "tutor_response"
        assert event(websocket)["state"] == "synthesizing"

        start(websocket, "en")
        assert event(websocket)["state"] == "cancelled"
        assert event(websocket)["state"] == "listening"


def test_speaking_rate_and_german_text_are_sent_to_tts() -> None:
    tts = FakeTtsProvider()
    with speech_socket(tts=tts) as (_, websocket, _session_id):
        event(websocket)
        websocket.send_json(
            {
                "type": "update_session",
                "mode": "conversation",
                "scenario": None,
                "cefr_level": "A2",
                "speaking_rate": 0.75,
            }
        )
        start(websocket)
        event(websocket)
        websocket.send_bytes(pcm16_sine(64))
        websocket.send_json({"type": "end_utterance"})
        for _ in range(4):
            event(websocket)
        expect_audio_reply(websocket)
    assert tts.requests == [
        ("Gern.", 0.75),
        ("Auf Deutsch sagt man: Ich wohne seit zwei Jahren hier.", 0.75),
        ("Möchtest du den Satz selbst wiederholen?", 0.75),
    ]
