from pathlib import Path

import pytest

from app.core.config import Settings
from app.providers.asr.fake import FakeAsrProvider
from app.providers.asr.faster_whisper import FasterWhisperAsrProvider
from app.providers.vad.fake import FakeVadProvider
from app.services.speech_input import UtteranceBuffer, UtteranceTooLongError
from tests.fixtures.audio import pcm16_silence, pcm16_sine


def speech_settings(vad_max_utterance_seconds: float = 45) -> Settings:
    return Settings(
        _env_file=None,
        app_env="test",
        vad_min_speech_ms=64,
        vad_min_silence_ms=100,
        vad_max_utterance_seconds=vad_max_utterance_seconds,
    )


async def test_vad_transitions_after_minimum_speech_and_silence() -> None:
    utterance = UtteranceBuffer(speech_settings(), FakeVadProvider())

    assert not await utterance.add_chunk(pcm16_sine(32))
    assert not await utterance.add_chunk(pcm16_sine(32))
    assert utterance.has_speech
    assert not await utterance.add_chunk(pcm16_silence(50))
    assert await utterance.add_chunk(pcm16_silence(50))


async def test_utterance_limit_is_enforced() -> None:
    utterance = UtteranceBuffer(speech_settings(vad_max_utterance_seconds=0.05), FakeVadProvider())

    with pytest.raises(UtteranceTooLongError):
        await utterance.add_chunk(pcm16_sine(64))


async def test_fake_asr_preserves_language_hint_and_timestamps() -> None:
    provider = FakeAsrProvider(transcript="Where is the station?", language="en")
    result = await provider.transcribe_pcm16(
        pcm16_sine(320), sample_rate=16_000, language_hint="de"
    )

    assert result.text == "Where is the station?"
    assert result.language == "de"
    assert result.language_probability == 0.99
    assert result.segments[0].end_seconds == pytest.approx(0.32)
    assert provider.last_language_hint == "de"


@pytest.mark.asyncio
async def test_cuda_asr_readiness_reports_missing_windows_runtime(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.providers.asr.faster_whisper.sys.platform", "win32")
    monkeypatch.setattr(
        "app.providers.asr.faster_whisper.ctypes.WinDLL",
        lambda _library: (_ for _ in ()).throw(OSError()),
    )
    provider = FasterWhisperAsrProvider(
        Settings(
            _env_file=None,
            asr_model=str(tmp_path),
            asr_device="cuda",
            asr_compute_type="float16",
        )
    )

    readiness = await provider.check_readiness()

    assert not readiness.ready
    assert readiness.detail is not None
    assert "cublas64_12.dll" in readiness.detail
