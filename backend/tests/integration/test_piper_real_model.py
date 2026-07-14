import asyncio
import io
import os
import wave
from pathlib import Path

import pytest

from app.core.config import Settings
from app.providers.tts.piper import PiperTtsProvider


@pytest.mark.real_model
@pytest.mark.asyncio
async def test_configured_piper_voice_synthesizes_german() -> None:
    if os.getenv("RUN_PIPER_INTEGRATION") != "1":
        pytest.skip("Set RUN_PIPER_INTEGRATION=1 to use the configured local Piper voice")
    settings = Settings(_env_file=None)
    if not await asyncio.to_thread(Path(settings.tts_model_path).is_file):
        pytest.skip("The configured Piper model is not available")
    provider = PiperTtsProvider(settings)
    readiness = await provider.check_readiness()
    assert readiness.ready, readiness.detail
    audio = await provider.synthesize("Grüß dich! Möchtest du Deutsch üben?", 0.92)
    with wave.open(io.BytesIO(audio.data), "rb") as wav_file:
        assert wav_file.getnframes() > 0
        assert wav_file.getframerate() == audio.sample_rate
