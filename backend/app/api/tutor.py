from fastapi import APIRouter, Request

from app.domain.tutor_response import TutorRequest, TutorResponse
from app.services.conversation import ConversationService

router = APIRouter(tags=["tutor"])


@router.post("/tutor/respond", response_model=TutorResponse)
async def respond(payload: TutorRequest, request: Request) -> TutorResponse:
    service: ConversationService = request.app.state.conversation_service
    result = await service.respond(payload)
    return result.response
