import asyncio
import ctypes
import importlib
import importlib.util
import os
import sys
from typing import Any

import numpy as np

from app.core.config import Settings
from app.providers.asr.base import AsrProvider, TranscriptionResult, TranscriptSegment
from app.providers.llm.base import ProviderReadiness


class FasterWhisperAsrProvider(AsrProvider):
    """Lazy, offline-safe Faster-Whisper adapter for CPU or CUDA."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._model: Any | None = None
        self._load_lock = asyncio.Lock()

    async def check_readiness(self) -> ProviderReadiness:
        if importlib.util.find_spec("faster_whisper") is None:
            return ProviderReadiness(
                ready=False,
                detail="Install the local speech extras with `make setup-speech`.",
            )
        if await asyncio.to_thread(os.path.isdir, self.settings.asr_model):
            if self.settings.asr_device == "cuda" and sys.platform == "win32":
                missing = []
                for library in ("cublas64_12.dll", "cudnn64_9.dll"):
                    try:
                        ctypes.WinDLL(library)
                    except OSError:
                        missing.append(library)
                if missing:
                    return ProviderReadiness(
                        ready=False,
                        detail=(
                            "CUDA speech recognition requires the CUDA 12 and cuDNN 9 "
                            f"runtime libraries. Missing: {', '.join(missing)}."
                        ),
                    )
            return ProviderReadiness(ready=True)
        if self.settings.offline_mode:
            return ProviderReadiness(
                ready=False,
                detail=(
                    "ASR_MODEL must point to a downloaded Faster-Whisper model directory "
                    "while OFFLINE_MODE=true."
                ),
            )
        return ProviderReadiness(ready=True)

    async def _get_model(self) -> Any:
        if self._model is not None:
            return self._model
        async with self._load_lock:
            whisper_module = importlib.import_module("faster_whisper")
            whisper_model = whisper_module.WhisperModel

            self._model = await asyncio.to_thread(
                whisper_model,
                self.settings.asr_model,
                device=self.settings.asr_device,
                compute_type=self.settings.asr_compute_type,
                local_files_only=self.settings.offline_mode,
            )
        return self._model

    async def transcribe_pcm16(
        self,
        audio: bytes,
        sample_rate: int,
        language_hint: str | None = None,
    ) -> TranscriptionResult:
        if sample_rate != 16_000:
            raise ValueError("Faster-Whisper input must be 16 kHz PCM")
        model = await self._get_model()
        samples = np.frombuffer(audio, dtype="<i2").astype(np.float32) / 32768.0

        def run() -> TranscriptionResult:
            segment_stream, info = model.transcribe(
                samples,
                language=language_hint,
                task="transcribe",
                beam_size=5,
                condition_on_previous_text=False,
            )
            segments = tuple(
                TranscriptSegment(
                    text=segment.text.strip(),
                    start_seconds=float(segment.start),
                    end_seconds=float(segment.end),
                )
                for segment in segment_stream
                if segment.text.strip()
            )
            return TranscriptionResult(
                text=" ".join(segment.text for segment in segments).strip(),
                language=str(info.language),
                language_probability=float(info.language_probability),
                segments=segments,
            )

        return await asyncio.to_thread(run)
