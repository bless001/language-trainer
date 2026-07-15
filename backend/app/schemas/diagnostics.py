from pydantic import BaseModel


class ProviderDiagnostic(BaseModel):
    provider: str
    model: str
    execution: str


class RuntimeDiagnosticsResponse(BaseModel):
    offline_mode: bool
    sample_rate: int = 16_000
    providers: dict[str, ProviderDiagnostic]
