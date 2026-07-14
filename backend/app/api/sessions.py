from fastapi import APIRouter, HTTPException, Request, status

from app.db.session import SessionFactory
from app.repositories.conversation import ConversationRepository
from app.schemas.sessions import SessionCreate, SessionResponse, TurnResponse

router = APIRouter(tags=["sessions"])


@router.post("/sessions", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
async def create_session(payload: SessionCreate, request: Request) -> SessionResponse:
    session_factory: SessionFactory = request.app.state.session_factory
    async with session_factory() as session:
        conversation = await ConversationRepository(session).create_session(
            payload.mode, payload.scenario
        )
        await session.commit()
        await session.refresh(conversation)
        return SessionResponse.model_validate(conversation)


@router.get("/sessions/{session_id}", response_model=SessionResponse)
async def get_session(session_id: str, request: Request) -> SessionResponse:
    session_factory: SessionFactory = request.app.state.session_factory
    async with session_factory() as session:
        conversation = await ConversationRepository(session).get_session(session_id)
        if conversation is None:
            raise HTTPException(status_code=404, detail="Conversation session not found")
        return SessionResponse.model_validate(conversation)


@router.get("/sessions/{session_id}/turns", response_model=list[TurnResponse])
async def get_session_turns(session_id: str, request: Request) -> list[TurnResponse]:
    session_factory: SessionFactory = request.app.state.session_factory
    async with session_factory() as session:
        repository = ConversationRepository(session)
        conversation = await repository.get_session(session_id)
        if conversation is None:
            raise HTTPException(status_code=404, detail="Conversation session not found")
        turns = await repository.list_turns(session_id)
        return [TurnResponse.model_validate(turn) for turn in turns]
