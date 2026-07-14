from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.providers.llm.base import TutorModel
from app.schemas.health import ComponentStatus, HealthComponents, HealthResponse

router = APIRouter(tags=["health"])


def _milestone_one_components(llm_status: ComponentStatus) -> HealthComponents:
    return HealthComponents(
        database="not_required",
        llm=llm_status,
        asr="not_required",
        vad="not_required",
        tts="not_required",
    )


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok", components=_milestone_one_components("ready"))


@router.get("/readiness", response_model=HealthResponse)
async def readiness(request: Request) -> HealthResponse | JSONResponse:
    provider: TutorModel = request.app.state.tutor_model
    result = await provider.check_readiness()
    if result.ready:
        return HealthResponse(status="ok", components=_milestone_one_components("ready"))
    payload = HealthResponse(
        status="not_ready",
        components=_milestone_one_components("unavailable"),
        error_code="LLM_UNAVAILABLE",
    )
    return JSONResponse(status_code=503, content=payload.model_dump())
