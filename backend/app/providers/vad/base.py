from abc import ABC, abstractmethod

from app.providers.llm.base import ProviderReadiness


class VadProvider(ABC):
    @abstractmethod
    async def speech_probability(self, audio: bytes, sample_rate: int) -> float:
        """Return the probability that a mono PCM16 chunk contains speech."""

    @abstractmethod
    async def check_readiness(self) -> ProviderReadiness:
        """Report whether the provider and local model are available."""

    async def reset(self) -> None:
        """Reset state between utterances."""
        return None

    async def close(self) -> None:
        """Release provider-owned resources."""
        return None
