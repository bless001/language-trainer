from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Correction(StrictModel):
    original: str = Field(min_length=1, max_length=1000)
    corrected: str = Field(min_length=1, max_length=1000)
    explanation: str = Field(min_length=1, max_length=2000)


class Example(StrictModel):
    german: str = Field(min_length=1, max_length=1000)
    english: str = Field(min_length=1, max_length=1000)


class VocabularyItem(StrictModel):
    term: str = Field(min_length=1, max_length=200)
    meaning: str = Field(min_length=1, max_length=1000)


class TutorResponse(StrictModel):
    spoken_reply: str = Field(min_length=1, max_length=1600)
    german: str = Field(min_length=1, max_length=4000)
    english_explanation: str | None = Field(default=None, max_length=4000)
    corrections: list[Correction] = Field(default_factory=list, max_length=10)
    examples: list[Example] = Field(default_factory=list, max_length=10)
    vocabulary: list[VocabularyItem] = Field(default_factory=list, max_length=10)
    follow_up_question: str | None = Field(default=None, max_length=1000)

    @field_validator("spoken_reply")
    @classmethod
    def spoken_reply_must_be_plain_text(cls, value: str) -> str:
        forbidden = ("```", "http://", "https://")
        if any(marker in value for marker in forbidden):
            raise ValueError("spoken_reply must not contain markdown fences or URLs")
        return value


TutorMode = Literal[
    "ask_tutor",
    "how_do_i_say",
    "correct_german",
    "conversation",
    "vocabulary",
]
TutorLevel = Literal["A1", "A2", "B1", "B2"]


class RecentTurn(StrictModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=8000)


class TutorRequest(StrictModel):
    message: str = Field(min_length=1, max_length=8000)
    session_id: str | None = Field(default=None, max_length=36)
    mode: TutorMode = "ask_tutor"
    cefr_level: TutorLevel = "A2"
    scenario: str | None = Field(default=None, max_length=200)
    preferred_explanation_language: Literal["en", "de"] = "en"
    correction_intensity: Literal["gentle", "balanced", "strict"] = "balanced"
    recent_turns: list[RecentTurn] = Field(default_factory=list, max_length=50)
