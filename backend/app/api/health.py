import asyncio

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.db.session import SessionFactory, check_database_readiness
from app.providers.llm.base import TutorModel
from app.schemas.health import ComponentStatus, HealthComponents, HealthResponse

router = APIRouter(tags=["health"])


def _components(database_status: ComponentStatus, llm_status: ComponentStatus) -> HealthComponents:
    return HealthComponents(
        database=database_status,
        llm=llm_status,
        asr="not_required",
        vad="not_required",
        tts="not_required",
    )


@router.get("/health", response_model=HealthResponse)
async def health(request: Request) -> HealthResponse:
    session_factory: SessionFactory = request.app.state.session_factory
    database_ready = await check_database_readiness(session_factory)
    database_status: ComponentStatus = "ready" if database_ready else "unavailable"
    return HealthResponse(status="ok", components=_components(database_status, "ready"))


@router.get("/readiness", response_model=HealthResponse)
async def readiness(request: Request) -> HealthResponse | JSONResponse:
    provider: TutorModel = request.app.state.tutor_model
    session_factory: SessionFactory = request.app.state.session_factory
    result, database_ready = await asyncio.gather(
        provider.check_readiness(), check_database_readiness(session_factory)
    )
    if result.ready and database_ready:
        return HealthResponse(status="ok", components=_components("ready", "ready"))
    database_status: ComponentStatus = "ready" if database_ready else "unavailable"
    llm_status: ComponentStatus = "ready" if result.ready else "unavailable"
    payload = HealthResponse(
        status="not_ready",
        components=_components(database_status, llm_status),
        error_code="LLM_UNAVAILABLE" if not result.ready else "DATABASE_FAILED",
    )
    return JSONResponse(status_code=503, content=payload.model_dump())
