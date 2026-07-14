import numpy as np

from app.providers.llm.base import ProviderReadiness
from app.providers.vad.base import VadProvider


class FakeVadProvider(VadProvider):
    """Energy-based deterministic VAD for tests and dependency-free development."""

    def __init__(self, rms_threshold: float = 0.01) -> None:
        self.rms_threshold = rms_threshold

    async def speech_probability(self, audio: bytes, sample_rate: int) -> float:
        _ = sample_rate
        if not audio:
            return 0.0
        samples = np.frombuffer(audio, dtype="<i2").astype(np.float32) / 32768.0
        rms = float(np.sqrt(np.mean(np.square(samples)))) if samples.size else 0.0
        return 0.99 if rms >= self.rms_threshold else 0.01

    async def check_readiness(self) -> ProviderReadiness:
        return ProviderReadiness(ready=True)
