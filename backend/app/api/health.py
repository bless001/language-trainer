import asyncio

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.db.session import SessionFactory, check_database_readiness
from app.providers.asr.base import AsrProvider
from app.providers.llm.base import TutorModel
from app.providers.tts.base import TtsProvider
from app.providers.vad.base import VadProvider
from app.schemas.health import ComponentStatus, HealthComponents, HealthResponse

router = APIRouter(tags=["health"])


def _components(
    database_status: ComponentStatus,
    llm_status: ComponentStatus,
    asr_status: ComponentStatus = "ready",
    vad_status: ComponentStatus = "ready",
    tts_status: ComponentStatus = "ready",
) -> HealthComponents:
    return HealthComponents(
        database=database_status,
        llm=llm_status,
        asr=asr_status,
        vad=vad_status,
        tts=tts_status,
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
    asr_provider: AsrProvider = request.app.state.asr_provider
    vad_provider: VadProvider = request.app.state.vad_provider
    tts_provider: TtsProvider = request.app.state.tts_provider
    session_factory: SessionFactory = request.app.state.session_factory
    result, asr_result, vad_result, tts_result, database_ready = await asyncio.gather(
        provider.check_readiness(),
        asr_provider.check_readiness(),
        vad_provider.check_readiness(),
        tts_provider.check_readiness(),
        check_database_readiness(session_factory),
    )
    if (
        result.ready
        and asr_result.ready
        and vad_result.ready
        and tts_result.ready
        and database_ready
    ):
        return HealthResponse(status="ok", components=_components("ready", "ready"))
    database_status: ComponentStatus = "ready" if database_ready else "unavailable"
    llm_status: ComponentStatus = "ready" if result.ready else "unavailable"
    payload = HealthResponse(
        status="not_ready",
        components=_components(
            database_status,
            llm_status,
            "ready" if asr_result.ready else "unavailable",
            "ready" if vad_result.ready else "unavailable",
            "ready" if tts_result.ready else "unavailable",
        ),
        error_code=(
            "LLM_UNAVAILABLE"
            if not result.ready
            else "MODEL_FILE_MISSING"
            if not asr_result.ready or not vad_result.ready or not tts_result.ready
            else "DATABASE_FAILED"
        ),
    )
    return JSONResponse(status_code=503, content=payload.model_dump())
