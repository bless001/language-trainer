"""Create the initial local learner and conversation schema.

Revision ID: 0001_initial
Revises:
Create Date: 2026-07-14
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "learner_profiles",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("native_language", sa.String(length=12), nullable=False),
        sa.Column("target_language", sa.String(length=12), nullable=False),
        sa.Column("cefr_level", sa.String(length=2), nullable=False),
        sa.Column("preferred_explanation_language", sa.String(length=12), nullable=False),
        sa.Column("preferred_speaking_rate", sa.Float(), nullable=False),
        sa.Column("correction_intensity", sa.String(length=12), nullable=False),
        sa.Column("interests", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "conversation_sessions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("mode", sa.String(length=32), nullable=False),
        sa.Column("scenario", sa.String(length=200), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "mistake_patterns",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("category", sa.String(length=100), nullable=False),
        sa.Column("incorrect_form", sa.Text(), nullable=False),
        sa.Column("correct_form", sa.Text(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("occurrence_count", sa.Integer(), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "conversation_turns",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("session_id", sa.String(length=36), nullable=False),
        sa.Column("sequence_number", sa.Integer(), nullable=False),
        sa.Column("speaker", sa.String(length=16), nullable=False),
        sa.Column("input_language", sa.String(length=12), nullable=True),
        sa.Column("transcript", sa.Text(), nullable=True),
        sa.Column("display_payload_json", sa.JSON(), nullable=True),
        sa.Column("spoken_text", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("latency_asr_ms", sa.Integer(), nullable=True),
        sa.Column("latency_llm_ms", sa.Integer(), nullable=True),
        sa.Column("latency_tts_first_byte_ms", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(["session_id"], ["conversation_sessions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("session_id", "sequence_number", name="uq_turn_session_sequence"),
    )
    op.create_index(
        op.f("ix_conversation_turns_session_id"),
        "conversation_turns",
        ["session_id"],
        unique=False,
    )
    op.create_table(
        "vocabulary_items",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("german_term", sa.String(length=300), nullable=False),
        sa.Column("english_meaning", sa.Text(), nullable=False),
        sa.Column("example_german", sa.Text(), nullable=True),
        sa.Column("example_english", sa.Text(), nullable=True),
        sa.Column("source_turn_id", sa.String(length=36), nullable=True),
        sa.Column("review_status", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["source_turn_id"], ["conversation_turns.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("vocabulary_items")
    op.drop_index(op.f("ix_conversation_turns_session_id"), table_name="conversation_turns")
    op.drop_table("conversation_turns")
    op.drop_table("mistake_patterns")
    op.drop_table("conversation_sessions")
    op.drop_table("learner_profiles")
