from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from app.providers.llm.base import ProviderReadiness


@dataclass(frozen=True, slots=True)
class TranscriptSegment:
    text: str
    start_seconds: float
    end_seconds: float


@dataclass(frozen=True, slots=True)
class TranscriptionResult:
    text: str
    language: str
    language_probability: float | None = None
    segments: tuple[TranscriptSegment, ...] = field(default_factory=tuple)


class AsrProvider(ABC):
    @abstractmethod
    async def transcribe_pcm16(
        self,
        audio: bytes,
        sample_rate: int,
        language_hint: str | None = None,
    ) -> TranscriptionResult:
        """Transcribe mono signed 16-bit PCM without translating it."""

    @abstractmethod
    async def check_readiness(self) -> ProviderReadiness:
        """Report whether the provider and its local model are available."""

    async def close(self) -> None:
        """Release provider-owned resources."""
        return None
