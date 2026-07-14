from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.domain.tutor_response import TutorLevel, TutorMode, TutorResponse


class SpeechMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")


class StartUtterance(SpeechMessage):
    type: Literal["start_utterance"]
    sample_rate: Literal[16000]
    channels: Literal[1]
    format: Literal["pcm_s16le"]
    language_hint: Literal["en", "de"] | None = None


class EndUtterance(SpeechMessage):
    type: Literal["end_utterance"]


class CancelResponse(SpeechMessage):
    type: Literal["cancel_response"]


class UpdateSession(SpeechMessage):
    type: Literal["update_session"]
    mode: TutorMode
    scenario: str | None = Field(default=None, max_length=200)
    cefr_level: TutorLevel


class StateEvent(SpeechMessage):
    type: Literal["state"] = "state"
    state: Literal[
        "idle",
        "listening",
        "transcribing",
        "thinking",
        "synthesizing",
        "speaking",
        "cancelled",
        "error",
    ]


class TranscriptFinalEvent(SpeechMessage):
    type: Literal["transcript_final"] = "transcript_final"
    text: str
    language: str
    language_probability: float | None = None


class TutorResponseEvent(SpeechMessage):
    type: Literal["tutor_response"] = "tutor_response"
    turn_id: str
    payload: TutorResponse


class ErrorEvent(SpeechMessage):
    type: Literal["error"] = "error"
    code: str
    message: str
    recoverable: bool = True
