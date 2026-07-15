from collections.abc import Sequence
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ConversationSessionModel, ConversationTurnModel
from app.domain.tutor_response import TutorRequest, TutorResponse


class ConversationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_session(self, mode: str, scenario: str | None) -> ConversationSessionModel:
        conversation = ConversationSessionModel(mode=mode, scenario=scenario)
        self.session.add(conversation)
        await self.session.flush()
        return conversation

    async def get_session(self, session_id: str) -> ConversationSessionModel | None:
        return await self.session.get(ConversationSessionModel, session_id)

    async def list_turns(self, session_id: str) -> Sequence[ConversationTurnModel]:
        result = await self.session.scalars(
            select(ConversationTurnModel)
            .where(ConversationTurnModel.session_id == session_id)
            .order_by(ConversationTurnModel.sequence_number)
        )
        return result.all()

    async def recent_turns(self, session_id: str, limit: int = 10) -> list[ConversationTurnModel]:
        result = await self.session.scalars(
            select(ConversationTurnModel)
            .where(ConversationTurnModel.session_id == session_id)
            .order_by(ConversationTurnModel.sequence_number.desc())
            .limit(limit)
        )
        return list(reversed(result.all()))

    async def add_exchange(
        self,
        session_id: str,
        request: TutorRequest,
        response: TutorResponse,
        llm_latency_ms: int,
        *,
        input_language: str = "unknown",
        asr_latency_ms: int | None = None,
    ) -> tuple[ConversationTurnModel, ConversationTurnModel]:
        current_sequence = await self.session.scalar(
            select(func.max(ConversationTurnModel.sequence_number)).where(
                ConversationTurnModel.session_id == session_id
            )
        )
        learner_turn = ConversationTurnModel(
            session_id=session_id,
            sequence_number=(current_sequence or 0) + 1,
            speaker="learner",
            input_language=input_language,
            transcript=request.message,
            latency_asr_ms=asr_latency_ms,
        )
        payload: dict[str, Any] = response.model_dump(mode="json")
        tutor_turn = ConversationTurnModel(
            session_id=session_id,
            sequence_number=(current_sequence or 0) + 2,
            speaker="tutor",
            input_language="de",
            display_payload_json=payload,
            spoken_text=response.spoken_reply,
            latency_llm_ms=llm_latency_ms,
        )
        self.session.add_all((learner_turn, tutor_turn))
        await self.session.flush()
        return learner_turn, tutor_turn

    async def set_tts_first_audio_latency(self, turn_id: str, latency_ms: int) -> None:
        await self.session.execute(
            update(ConversationTurnModel)
            .where(ConversationTurnModel.id == turn_id)
            .values(latency_tts_first_byte_ms=latency_ms)
        )
