from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import (
    JSON,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def utc_now() -> datetime:
    return datetime.now(UTC)


def new_uuid() -> str:
    return str(uuid4())


class LearnerProfileModel(Base):
    __tablename__ = "learner_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    native_language: Mapped[str] = mapped_column(String(12), default="en")
    target_language: Mapped[str] = mapped_column(String(12), default="de")
    cefr_level: Mapped[str] = mapped_column(String(2), default="A2")
    preferred_explanation_language: Mapped[str] = mapped_column(String(12), default="en")
    preferred_speaking_rate: Mapped[float] = mapped_column(Float, default=0.92)
    correction_intensity: Mapped[str] = mapped_column(String(12), default="balanced")
    interests: Mapped[list[str]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )


class ConversationSessionModel(Base):
    __tablename__ = "conversation_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    mode: Mapped[str] = mapped_column(String(32), nullable=False)
    scenario: Mapped[str | None] = mapped_column(String(200))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    turns: Mapped[list["ConversationTurnModel"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="ConversationTurnModel.sequence_number",
    )


class ConversationTurnModel(Base):
    __tablename__ = "conversation_turns"
    __table_args__ = (
        UniqueConstraint("session_id", "sequence_number", name="uq_turn_session_sequence"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    session_id: Mapped[str] = mapped_column(
        ForeignKey("conversation_sessions.id", ondelete="CASCADE"), index=True
    )
    sequence_number: Mapped[int] = mapped_column(Integer, nullable=False)
    speaker: Mapped[str] = mapped_column(String(16), nullable=False)
    input_language: Mapped[str | None] = mapped_column(String(12))
    transcript: Mapped[str | None] = mapped_column(Text)
    display_payload_json: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    spoken_text: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    latency_asr_ms: Mapped[int | None] = mapped_column(Integer)
    latency_llm_ms: Mapped[int | None] = mapped_column(Integer)
    latency_tts_first_byte_ms: Mapped[int | None] = mapped_column(Integer)

    session: Mapped[ConversationSessionModel] = relationship(back_populates="turns")


class MistakePatternModel(Base):
    __tablename__ = "mistake_patterns"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    incorrect_form: Mapped[str] = mapped_column(Text, nullable=False)
    correct_form: Mapped[str] = mapped_column(Text, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    occurrence_count: Mapped[int] = mapped_column(Integer, default=1)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    status: Mapped[str] = mapped_column(String(20), default="active")


class VocabularyItemModel(Base):
    __tablename__ = "vocabulary_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    german_term: Mapped[str] = mapped_column(String(300), nullable=False)
    english_meaning: Mapped[str] = mapped_column(Text, nullable=False)
    example_german: Mapped[str | None] = mapped_column(Text)
    example_english: Mapped[str | None] = mapped_column(Text)
    source_turn_id: Mapped[str | None] = mapped_column(
        ForeignKey("conversation_turns.id", ondelete="SET NULL")
    )
    review_status: Mapped[str] = mapped_column(String(20), default="new")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    last_reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
