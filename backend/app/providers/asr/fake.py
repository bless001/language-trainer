from app.providers.asr.base import AsrProvider, TranscriptionResult, TranscriptSegment
from app.providers.llm.base import ProviderReadiness


class FakeAsrProvider(AsrProvider):
    def __init__(
        self,
        transcript: str = "Wie kann ich einen Termin machen?",
        language: str = "de",
    ) -> None:
        self.transcript = transcript
        self.language = language
        self.last_language_hint: str | None = None

    async def transcribe_pcm16(
        self,
        audio: bytes,
        sample_rate: int,
        language_hint: str | None = None,
    ) -> TranscriptionResult:
        self.last_language_hint = language_hint
        duration = len(audio) / (sample_rate * 2)
        return TranscriptionResult(
            text=self.transcript,
            language=language_hint or self.language,
            language_probability=0.99,
            segments=(TranscriptSegment(self.transcript, 0.0, duration),),
        )

    async def check_readiness(self) -> ProviderReadiness:
        return ProviderReadiness(ready=True)
