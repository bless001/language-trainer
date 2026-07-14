import asyncio
import importlib
import importlib.util
from typing import Any

import numpy as np

from app.providers.llm.base import ProviderReadiness
from app.providers.vad.base import VadProvider


class SileroVadProvider(VadProvider):
    """Lazy Silero adapter using package-bundled local model data."""

    def __init__(self) -> None:
        self._model: Any | None = None
        self._load_lock = asyncio.Lock()

    async def check_readiness(self) -> ProviderReadiness:
        if importlib.util.find_spec("silero_vad") is None:
            return ProviderReadiness(
                ready=False,
                detail="Install the local speech extras with `make setup-speech`.",
            )
        return ProviderReadiness(ready=True)

    async def _get_model(self) -> Any:
        if self._model is not None:
            return self._model
        async with self._load_lock:
            silero_module = importlib.import_module("silero_vad")
            load_silero_vad = silero_module.load_silero_vad

            self._model = await asyncio.to_thread(load_silero_vad, onnx=False)
        return self._model

    async def speech_probability(self, audio: bytes, sample_rate: int) -> float:
        if sample_rate != 16_000:
            raise ValueError("Silero input must be 16 kHz PCM")
        if not audio:
            return 0.0
        model = await self._get_model()
        torch = importlib.import_module("torch")

        samples = np.frombuffer(audio, dtype="<i2").astype(np.float32) / 32768.0
        tensor = torch.from_numpy(samples)
        probability = await asyncio.to_thread(model, tensor, sample_rate)
        return float(probability.item())

    async def reset(self) -> None:
        if self._model is not None:
            await asyncio.to_thread(self._model.reset_states)
