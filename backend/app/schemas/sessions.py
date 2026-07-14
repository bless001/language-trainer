from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.domain.tutor_response import TutorMode


class SessionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: TutorMode = "ask_tutor"
    scenario: str | None = Field(default=None, max_length=200)


class SessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    mode: TutorMode
    scenario: str | None
    started_at: datetime
    ended_at: datetime | None


class TurnResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    session_id: str
    sequence_number: int
    speaker: str
    input_language: str | None
    transcript: str | None
    display_payload_json: dict[str, object] | None
    spoken_text: str | None
    created_at: datetime
    latency_asr_ms: int | None
    latency_llm_ms: int | None
    latency_tts_first_byte_ms: int | None
