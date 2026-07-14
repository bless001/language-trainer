from typing import Literal

from pydantic import BaseModel

ComponentStatus = Literal["ready", "unavailable", "not_required"]


class HealthComponents(BaseModel):
    database: ComponentStatus
    llm: ComponentStatus
    asr: ComponentStatus
    vad: ComponentStatus
    tts: ComponentStatus


class HealthResponse(BaseModel):
    status: Literal["ok", "not_ready"]
    components: HealthComponents
    error_code: str | None = None
