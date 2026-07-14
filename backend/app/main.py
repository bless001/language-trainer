import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.api.health import router as health_router
from app.api.sessions import router as sessions_router
from app.api.settings import router as settings_router
from app.api.tutor import router as tutor_router
from app.core.config import Settings, get_settings
from app.core.errors import DeutschFlowError
from app.core.logging import configure_logging
from app.db.session import create_database, initialize_database
from app.orchestrator.conversation_orchestrator import ConversationOrchestrator
from app.providers.llm.base import TutorModel
from app.providers.llm.fake import FakeTutorModel
from app.providers.llm.llama_cpp import LlamaCppTutorModel

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None, tutor_model: TutorModel | None = None) -> FastAPI:
    active_settings = settings or get_settings()
    configure_logging(active_settings.log_level)
    active_model = tutor_model or (
        FakeTutorModel()
        if active_settings.llm_provider == "fake"
        else LlamaCppTutorModel(active_settings)
    )
    engine, session_factory = create_database(active_settings)

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        await initialize_database(engine, session_factory, active_settings.database_url)
        readiness = await active_model.check_readiness()
        application.state.startup_llm_ready = readiness.ready
        if not readiness.ready:
            logger.warning("startup_component_unavailable component=llm")
        yield
        await active_model.close()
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
