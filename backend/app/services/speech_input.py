from dataclasses import dataclass, field

from app.core.config import Settings
from app.providers.vad.base import VadProvider


class AudioFormatError(ValueError):
    pass


class UtteranceTooLongError(ValueError):
    pass


@dataclass(slots=True)
class UtteranceBuffer:
    settings: Settings
    vad_provider: VadProvider
    sample_rate: int = 16_000
    audio: bytearray = field(default_factory=bytearray)
    speech_ms: float = 0
    silence_after_speech_ms: float = 0

    async def add_chunk(self, chunk: bytes) -> bool:
        if not chunk or len(chunk) % 2:
            raise AudioFormatError("PCM16 frames must contain complete signed 16-bit samples")
        self.audio.extend(chunk)
        duration_ms = len(chunk) / 2 / self.sample_rate * 1000
        if self.duration_seconds > self.settings.vad_max_utterance_seconds:
            raise UtteranceTooLongError

        probability = await self.vad_provider.speech_probability(chunk, self.sample_rate)
        if probability >= self.settings.vad_threshold:
            self.speech_ms += duration_ms
            self.silence_after_speech_ms = 0
        elif self.speech_ms >= self.settings.vad_min_speech_ms:
            self.silence_after_speech_ms += duration_ms
        return self.has_speech and (
            self.silence_after_speech_ms >= self.settings.vad_min_silence_ms
        )

    @property
    def has_speech(self) -> bool:
        return self.speech_ms >= self.settings.vad_min_speech_ms

    @property
    def duration_seconds(self) -> float:
        return len(self.audio) / 2 / self.sample_rate

    def bytes(self) -> bytes:
        return bytes(self.audio)
