import asyncio
import io
import math
import struct
import wave

from app.providers.llm.base import ProviderReadiness
from app.providers.tts.base import SynthesizedAudio, TtsProvider


class FakeTtsProvider(TtsProvider):
    """Deterministic in-memory WAV generator for tests and local UI work."""

    def __init__(self, delay_seconds: float = 0) -> None:
        self.delay_seconds = delay_seconds
        self.requests: list[tuple[str, float]] = []

    async def synthesize(self, text: str, speaking_rate: float) -> SynthesizedAudio:
        self.requests.append((text, speaking_rate))
        if self.delay_seconds:
            await asyncio.sleep(self.delay_seconds)
        sample_rate = 16_000
        duration = max(0.08, min(0.35, len(text) / 150))
        frame_count = int(sample_rate * duration)
        stream = io.BytesIO()
        with wave.open(stream, "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            frames = bytearray()
            for index in range(frame_count):
                amplitude = int(1800 * math.sin(2 * math.pi * 440 * index / sample_rate))
                frames.extend(struct.pack("<h", amplitude))
            wav_file.writeframes(frames)
        return SynthesizedAudio(stream.getvalue(), "audio/wav", sample_rate)

    async def check_readiness(self) -> ProviderReadiness:
        return ProviderReadiness(ready=True)
