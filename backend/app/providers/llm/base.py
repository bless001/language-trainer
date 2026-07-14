from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Literal, TypedDict


class ChatMessage(TypedDict):
    role: Literal["system", "user", "assistant"]
    content: str


@dataclass(frozen=True, slots=True)
class ProviderReadiness:
    ready: bool
    detail: str | None = None


class TutorModel(ABC):
    @abstractmethod
    async def generate(self, messages: list[ChatMessage]) -> str:
        """Generate one raw tutor response."""

    @abstractmethod
    async def check_readiness(self) -> ProviderReadiness:
        """Return reachability without raising learner-facing errors."""

    async def close(self) -> None:
        """Release resources owned by the provider."""
        return None
