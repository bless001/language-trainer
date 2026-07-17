import asyncio
import importlib
import importlib.util
import io
import wave
from pathlib import Path
from typing import Any

from app.core.config import Settings
from app.providers.llm.base import ProviderReadiness
from app.providers.tts.base import SynthesizedAudio, TtsProvider
from app.services.model_integrity import validate_model_files


class PiperTtsProvider(TtsProvider):
    """Lazy Piper adapter that reads a pre-downloaded local voice."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._voice: Any | None = None
        self._load_lock = asyncio.Lock()

    async def check_readiness(self) -> ProviderReadiness:
        if importlib.util.find_spec("piper") is None:
            return ProviderReadiness(
                ready=False,
                detail="Install the local speech extras with `make setup-speech`.",
            )
        if self.settings.tts_use_cuda:
            onnxruntime = importlib.import_module("onnxruntime")
            if "CUDAExecutionProvider" not in onnxruntime.get_available_providers():
                return ProviderReadiness(
                    ready=False,
                    detail=(
                        "TTS_USE_CUDA=true requires an ONNX Runtime build with "
                        "CUDAExecutionProvider; use CPU or install the matching local CUDA runtime."
                    ),
                )
        error = await asyncio.to_thread(
            validate_model_files,
            Path(self.settings.tts_model_path),
            Path(self.settings.tts_config_path),
            self.settings.tts_model_sha256,
            self.settings.tts_config_sha256,
        )
        return ProviderReadiness(ready=error is None, detail=error)

    async def _get_voice(self) -> Any:
        if self._voice is not None:
            return self._voice
        async with self._load_lock:
            if self._voice is None:
                piper = importlib.import_module("piper")
                self._voice = await asyncio.to_thread(
                    piper.PiperVoice.load,
                    self.settings.tts_model_path,
                    config_path=self.settings.tts_config_path,
                    use_cuda=self.settings.tts_use_cuda,
                )
        return self._voice

    async def synthesize(self, text: str, speaking_rate: float) -> SynthesizedAudio:
        voice = await self._get_voice()
        piper = importlib.import_module("piper")

        def run() -> SynthesizedAudio:
            stream = io.BytesIO()
            synthesis_config = piper.SynthesisConfig(length_scale=1 / speaking_rate)
            with wave.open(stream, "wb") as wav_file:
                voice.synthesize_wav(text, wav_file, syn_config=synthesis_config)
                sample_rate = wav_file.getframerate()
            return SynthesizedAudio(stream.getvalue(), "audio/wav", sample_rate)

        return await asyncio.to_thread(run)
