from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.domain.tutor_response import TutorLevel

CorrectionIntensity = Literal["gentle", "balanced", "strict"]


class LearnerSettingsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    native_language: str
    target_language: str
    cefr_level: TutorLevel
    preferred_explanation_language: Literal["en", "de"]
    preferred_speaking_rate: float
    correction_intensity: CorrectionIntensity
    interests: list[str]
    created_at: datetime
    updated_at: datetime


class LearnerSettingsPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cefr_level: TutorLevel | None = None
    preferred_explanation_language: Literal["en", "de"] | None = None
    preferred_speaking_rate: float | None = Field(default=None, ge=0.6, le=1.4)
    correction_intensity: CorrectionIntensity | None = None
    interests: list[str] | None = Field(default=None, max_length=50)

    @model_validator(mode="after")
    def require_change(self) -> "LearnerSettingsPatch":
        if not self.model_fields_set:
            raise ValueError("At least one setting must be supplied")
        return self
