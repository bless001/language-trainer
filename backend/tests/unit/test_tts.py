import asyncio
import io
import json
import wave
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.config import Settings
from app.domain.tutor_response import TutorResponse
from app.providers.tts.fake import FakeTtsProvider
from app.providers.tts.piper import PiperTtsProvider
from app.services.model_integrity import sha256_file, validate_model_files
from app.services.tts_text import select_german_tts_text, split_tts_sentences


def response() -> TutorResponse:
    return TutorResponse(
        spoken_reply="Grüß dich! Das ist schön.",
        german="Grüß dich!",
        english_explanation="This must never be spoken.",
        examples=[{"german": "Wie geht's?", "english": "How are you?"}],
        follow_up_question="Möchtest du üben?",
    )


def directory_entries(path: Path) -> list[Path]:
    return list(path.iterdir())


def test_selects_only_spoken_german_and_preserves_characters() -> None:
    selected = select_german_tts_text(response())
    assert selected == "Grüß dich! Das ist schön. Möchtest du üben?"
    assert "never" not in selected
    assert split_tts_sentences(selected) == (
        "Grüß dich!",
        "Das ist schön.",
        "Möchtest du üben?",
    )


def test_long_sentence_chunks_remain_bounded() -> None:
    chunks = split_tts_sentences("Wort " * 90, max_chars=50)
    assert chunks
    assert all(len(chunk) <= 50 for chunk in chunks)


@pytest.mark.asyncio
async def test_fake_tts_returns_valid_in_memory_wav() -> None:
    provider = FakeTtsProvider()
    audio = await provider.synthesize("Schön!", 1.1)
    with wave.open(io.BytesIO(audio.data), "rb") as wav_file:
        assert wav_file.getnchannels() == 1
        assert wav_file.getframerate() == 16_000
    assert provider.requests == [("Schön!", 1.1)]


@pytest.mark.asyncio
async def test_fake_tts_does_not_create_temporary_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    await FakeTtsProvider().synthesize("Nur im Arbeitsspeicher.", 0.92)
    assert await asyncio.to_thread(directory_entries, tmp_path) == []


def test_model_integrity_validates_json_and_checksums(tmp_path: Path) -> None:
    model = tmp_path / "voice.onnx"
    config = tmp_path / "voice.onnx.json"
    model.write_bytes(b"local model")
    config.write_text(json.dumps({"audio": {"sample_rate": 22050}}), encoding="utf-8")
    assert (
        validate_model_files(
            model,
            config,
            sha256_file(model),
            sha256_file(config),
        )
        is None
    )
    assert "checksum does not match" in (validate_model_files(model, config, "0" * 64) or "")


@pytest.mark.asyncio
async def test_piper_cuda_readiness_rejects_cpu_only_onnxruntime(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    model = tmp_path / "voice.onnx"
    config = tmp_path / "voice.onnx.json"
    model.write_bytes(b"local model")
    config.write_text(json.dumps({"audio": {"sample_rate": 22050}}), encoding="utf-8")
    monkeypatch.setattr(
        "app.providers.tts.piper.importlib.import_module",
        lambda _name: SimpleNamespace(get_available_providers=lambda: ["CPUExecutionProvider"]),
    )
    provider = PiperTtsProvider(
        Settings(
            _env_file=None,
            tts_use_cuda=True,
            tts_model_path=str(model),
            tts_config_path=str(config),
        )
    )

    readiness = await provider.check_readiness()

    assert not readiness.ready
    assert readiness.detail is not None
    assert "CUDAExecutionProvider" in readiness.detail
