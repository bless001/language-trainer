import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.api.conversation import router as conversation_router
from app.api.diagnostics import router as diagnostics_router
from app.api.health import router as health_router
from app.api.sessions import router as sessions_router
from app.api.settings import router as settings_router
from app.api.tutor import router as tutor_router
from app.core.config import Settings, get_settings
from app.core.errors import DeutschFlowError
from app.core.logging import bind_correlation_id, configure_logging, reset_correlation_id
from app.db.session import create_database, initialize_database
from app.orchestrator.conversation_orchestrator import ConversationOrchestrator
from app.providers.asr.base import AsrProvider
from app.providers.asr.fake import FakeAsrProvider
from app.providers.asr.faster_whisper import FasterWhisperAsrProvider
from app.providers.llm.base import TutorModel
from app.providers.llm.fake import FakeTutorModel
from app.providers.llm.llama_cpp import LlamaCppTutorModel
from app.providers.tts.base import TtsProvider
from app.providers.tts.fake import FakeTtsProvider
from app.providers.tts.piper import PiperTtsProvider
from app.providers.vad.base import VadProvider
from app.providers.vad.fake import FakeVadProvider
from app.providers.vad.silero import SileroVadProvider
from app.services.conversation import ConversationService

logger = logging.getLogger(__name__)


def create_app(
    settings: Settings | None = None,
    tutor_model: TutorModel | None = None,
    asr_provider: AsrProvider | None = None,
    vad_provider: VadProvider | None = None,
    tts_provider: TtsProvider | None = None,
) -> FastAPI:
    active_settings = settings or get_settings()
    configure_logging(active_settings.log_level, active_settings.structured_logging)
    active_model = tutor_model or (
        FakeTutorModel()
        if active_settings.llm_provider == "fake"
        else LlamaCppTutorModel(active_settings)
    )
    engine, session_factory = create_database(active_settings)
    active_asr = asr_provider or (
        FakeAsrProvider()
        if active_settings.asr_provider == "fake" or active_settings.app_env == "test"
        else FasterWhisperAsrProvider(active_settings)
    )
    active_vad = vad_provider or (
        FakeVadProvider()
        if active_settings.vad_provider == "fake" or active_settings.app_env == "test"
        else SileroVadProvider()
    )
    active_tts = tts_provider or (
        FakeTtsProvider()
        if active_settings.tts_provider == "fake" or active_settings.app_env == "test"
        else PiperTtsProvider(active_settings)
    )

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        await initialize_database(engine, session_factory, active_settings.database_url)
        llm_readiness, asr_readiness, vad_readiness, tts_readiness = await asyncio.gather(
            active_model.check_readiness(),
            active_asr.check_readiness(),
            active_vad.check_readiness(),
            active_tts.check_readiness(),
        )
        application.state.startup_llm_ready = llm_readiness.ready
        if not llm_readiness.ready:
            logger.warning("startup_component_unavailable component=llm")
        if not asr_readiness.ready:
            logger.warning("startup_component_unavailable component=asr")
        if not vad_readiness.ready:
            logger.warning("startup_component_unavailable component=vad")
        if not tts_readiness.ready:
            logger.warning("startup_component_unavailable component=tts")
        yield
        await asyncio.gather(
            active_model.close(), active_asr.close(), active_vad.close(), active_tts.close()
        )
        await engine.dispose()

    application = FastAPI(
        title="DeutschFlow Local API",
        version="0.1.0",
        docs_url="/api/docs" if active_settings.app_env != "production" else None,
        redoc_url=None,
        lifespan=lifespan,
    )
    application.state.settings = active_settings
    application.state.tutor_model = active_model
    application.state.orchestrator = ConversationOrchestrator(active_model)
    application.state.database_engine = engine
    application.state.session_factory = session_factory
    application.state.asr_provider = active_asr
    application.state.vad_provider = active_vad
    application.state.tts_provider = active_tts
    application.state.conversation_service = ConversationService(
        application.state.orchestrator, session_factory
    )

    @application.middleware("http")
    async def correlation_middleware(request: Request, call_next: Any) -> Any:
        supplied = request.headers.get("X-Correlation-ID", "").strip()
        safe_supplied = (
            supplied[:64]
            if supplied and all(character.isalnum() or character in "-_." for character in supplied)
            else ""
        )
        correlation_id = safe_supplied or str(uuid4())
        token = bind_correlation_id(correlation_id)
        try:
            response = await call_next(request)
            response.headers["X-Correlation-ID"] = correlation_id
            return response
        finally:
            reset_correlation_id(token)

    application.add_middleware(
        CORSMiddleware,
        allow_origins=[active_settings.frontend_origin],
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH"],
        allow_headers=["Content-Type", "Authorization"],
    )
    application.include_router(health_router, prefix="/api/v1")
    application.include_router(settings_router, prefix="/api/v1")
    application.include_router(sessions_router, prefix="/api/v1")
    application.include_router(tutor_router, prefix="/api/v1")
    application.include_router(conversation_router, prefix="/api/v1")
    application.include_router(diagnostics_router, prefix="/api/v1")

    @application.exception_handler(DeutschFlowError)
    async def deutschflow_error_handler(_request: Request, exc: DeutschFlowError) -> JSONResponse:
        status_code = 503 if exc.code == "LLM_UNAVAILABLE" else 502
        if exc.code == "DATABASE_FAILED":
            status_code = 500
        return JSONResponse(
            status_code=status_code,
            content={"code": exc.code, "message": exc.user_message},
        )

    @application.exception_handler(SQLAlchemyError)
    async def database_error_handler(_request: Request, _exc: SQLAlchemyError) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content={
                "code": "DATABASE_FAILED",
                "message": "The local learning history could not be saved. Please try again.",
            },
        )

    return application


app = create_app()
