from urllib.parse import urlsplit

from fastapi import APIRouter, HTTPException, Request

from app.core.config import Settings
from app.schemas.diagnostics import ProviderDiagnostic, RuntimeDiagnosticsResponse

router = APIRouter(tags=["diagnostics"])


def _safe_endpoint(value: str) -> str:
    parsed = urlsplit(value)
    host = parsed.hostname or "local"
    if ":" in host:
        host = f"[{host}]"
    port = f":{parsed.port}" if parsed.port is not None else ""
    return f"{parsed.scheme}://{host}{port}"


@router.get("/diagnostics", response_model=RuntimeDiagnosticsResponse)
async def diagnostics(request: Request) -> RuntimeDiagnosticsResponse:
    settings: Settings = request.app.state.settings
    if settings.app_env == "production":
        raise HTTPException(status_code=404, detail="Not found")
    return RuntimeDiagnosticsResponse(
        offline_mode=settings.offline_mode,
        providers={
            "llm": ProviderDiagnostic(
                provider=settings.llm_provider,
                model=settings.llm_model_name,
                execution=_safe_endpoint(settings.resolved_llm_base_url),
            ),
            "asr": ProviderDiagnostic(
                provider=settings.asr_provider,
                model=settings.asr_model,
                execution=(
                    f"{settings.asr_device}/{settings.asr_compute_type}"
                    if settings.asr_provider != "fake"
                    else "fake"
                ),
            ),
            "vad": ProviderDiagnostic(
                provider=settings.vad_provider,
                model="package-local" if settings.vad_provider == "silero" else "synthetic",
                execution="cpu",
            ),
            "tts": ProviderDiagnostic(
                provider=settings.tts_provider,
                model=settings.tts_model_path,
                execution="cuda" if settings.tts_use_cuda else "cpu",
            ),
        },
    )
