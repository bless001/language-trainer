from time import perf_counter

from fastapi import APIRouter, HTTPException, Request
from sqlalchemy.exc import SQLAlchemyError

from app.core.errors import DatabaseFailedError
from app.db.session import SessionFactory
from app.domain.tutor_response import RecentTurn, TutorRequest, TutorResponse
from app.orchestrator.conversation_orchestrator import ConversationOrchestrator
from app.repositories.conversation import ConversationRepository
from app.repositories.learner_profile import LearnerProfileRepository

router = APIRouter(tags=["tutor"])


@router.post("/tutor/respond", response_model=TutorResponse)
async def respond(payload: TutorRequest, request: Request) -> TutorResponse:
    orchestrator: ConversationOrchestrator = request.app.state.orchestrator
    session_factory: SessionFactory = request.app.state.session_factory
    try:
        async with session_factory() as session:
            profile = await LearnerProfileRepository(session).get_or_create_default()
            profile_updates = {
                "preferred_explanation_language": profile.preferred_explanation_language,
                "correction_intensity": profile.correction_intensity,
            }
            if payload.session_id is None:
                enriched_payload = payload.model_copy(update=profile_updates)
                return await orchestrator.respond(enriched_payload)

            repository = ConversationRepository(session)
            conversation = await repository.get_session(payload.session_id)
            if conversation is None:
                raise HTTPException(status_code=404, detail="Conversation session not found")
            stored_turns = await repository.recent_turns(payload.session_id)

        recent_turns: list[RecentTurn] = []
        for turn in stored_turns:
            if turn.speaker == "learner" and turn.transcript:
                recent_turns.append(RecentTurn(role="user", content=turn.transcript))
            elif turn.speaker == "tutor" and turn.display_payload_json:
                german = turn.display_payload_json.get("german")
                if isinstance(german, str) and german:
                    recent_turns.append(RecentTurn(role="assistant", content=german))

        enriched_payload = payload.model_copy(
            update={"recent_turns": recent_turns, **profile_updates}
        )
        started = perf_counter()
        tutor_response = await orchestrator.respond(enriched_payload)
        llm_latency_ms = round((perf_counter() - started) * 1000)

        async with session_factory() as session:
            repository = ConversationRepository(session)
            await repository.add_exchange(
                payload.session_id, payload, tutor_response, llm_latency_ms
            )
            await session.commit()
        return tutor_response
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        raise DatabaseFailedError from exc
