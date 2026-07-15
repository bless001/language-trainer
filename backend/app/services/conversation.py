from dataclasses import dataclass
from time import perf_counter

from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError

from app.core.errors import DatabaseFailedError
from app.db.models import ConversationTurnModel
from app.db.session import SessionFactory
from app.domain.tutor_response import RecentTurn, TutorRequest, TutorResponse
from app.orchestrator.conversation_orchestrator import ConversationOrchestrator
from app.repositories.conversation import ConversationRepository
from app.repositories.learner_profile import LearnerProfileRepository


@dataclass(frozen=True, slots=True)
class ConversationResult:
    response: TutorResponse
    turn_id: str | None
    llm_latency_ms: int


class ConversationService:
    def __init__(
        self,
        orchestrator: ConversationOrchestrator,
        session_factory: SessionFactory,
    ) -> None:
        self.orchestrator = orchestrator
        self.session_factory = session_factory

    async def respond(
        self,
        payload: TutorRequest,
        *,
        input_language: str = "unknown",
        asr_latency_ms: int | None = None,
    ) -> ConversationResult:
        try:
            profile_updates, stored_turns = await self._load_context(payload.session_id)
            recent_turns: list[RecentTurn] = []
            for turn in stored_turns:
                if turn.speaker == "learner" and turn.transcript:
                    recent_turns.append(RecentTurn(role="user", content=turn.transcript))
                elif turn.speaker == "tutor" and turn.display_payload_json:
                    german = turn.display_payload_json.get("german")
                    if isinstance(german, str) and german:
                        recent_turns.append(RecentTurn(role="assistant", content=german))

            enriched = payload.model_copy(update={"recent_turns": recent_turns, **profile_updates})
            started = perf_counter()
            response = await self.orchestrator.respond(enriched)
            llm_latency_ms = round((perf_counter() - started) * 1000)
            if payload.session_id is None:
                return ConversationResult(response, None, llm_latency_ms)

            async with self.session_factory() as session:
                _, tutor_turn = await ConversationRepository(session).add_exchange(
                    payload.session_id,
                    payload,
                    response,
                    llm_latency_ms,
                    input_language=input_language,
                    asr_latency_ms=asr_latency_ms,
                )
                await session.commit()
                turn_id = tutor_turn.id
            return ConversationResult(response, turn_id, llm_latency_ms)
        except HTTPException:
            raise
        except SQLAlchemyError as exc:
            raise DatabaseFailedError from exc

    async def _load_context(
        self, session_id: str | None
    ) -> tuple[dict[str, str], list[ConversationTurnModel]]:
        async with self.session_factory() as session:
            profile = await LearnerProfileRepository(session).get_or_create_default()
            updates = {
                "preferred_explanation_language": profile.preferred_explanation_language,
                "correction_intensity": profile.correction_intensity,
            }
            if session_id is None:
                return updates, []
            repository = ConversationRepository(session)
            conversation = await repository.get_session(session_id)
            if conversation is None:
                raise HTTPException(status_code=404, detail="Conversation session not found")
            return updates, list(await repository.recent_turns(session_id))

    async def record_tts_first_audio(self, turn_id: str | None, latency_ms: int) -> None:
        if turn_id is None:
            return
        try:
            async with self.session_factory() as session:
                await ConversationRepository(session).set_tts_first_audio_latency(
                    turn_id, latency_ms
                )
                await session.commit()
        except SQLAlchemyError as exc:
            raise DatabaseFailedError from exc
