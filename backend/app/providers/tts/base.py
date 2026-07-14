from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.providers.llm.base import ProviderReadiness


@dataclass(frozen=True, slots=True)
class SynthesizedAudio:
    data: bytes
    content_type: str
    sample_rate: int


class TtsProvider(ABC):
    @abstractmethod
    async def synthesize(self, text: str, speaking_rate: float) -> SynthesizedAudio:
        """Synthesize one sentence as audio without persisting it."""

    @abstractmethod
    async def check_readiness(self) -> ProviderReadiness:
        """Report whether the provider and its local voice are available."""

    async def close(self) -> None:
        """Release provider-owned resources."""
        return None
