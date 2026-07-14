from fastapi import APIRouter, Request

from app.domain.tutor_response import TutorRequest, TutorResponse
from app.orchestrator.conversation_orchestrator import ConversationOrchestrator

router = APIRouter(tags=["tutor"])


@router.post("/tutor/respond", response_model=TutorResponse)
async def respond(payload: TutorRequest, request: Request) -> TutorResponse:
    orchestrator: ConversationOrchestrator = request.app.state.orchestrator
    return await orchestrator.respond(payload)
