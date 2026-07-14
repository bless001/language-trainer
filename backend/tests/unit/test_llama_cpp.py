import httpx

from app.core.config import Settings
from app.providers.llm.llama_cpp import LlamaCppTutorModel


async def test_generate_uses_openai_compatible_endpoint_and_auth() -> None:
    captured_request: httpx.Request | None = None

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal captured_request
        captured_request = request
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": '{"spoken_reply":"Hallo","german":"Hallo"}'}}]
            },
        )

    settings = Settings(
        _env_file=None,
        llm_base_url="http://localhost:8080",
        llm_api_key="local-secret",
    )
    client = httpx.AsyncClient(
        base_url=settings.resolved_llm_base_url,
        transport=httpx.MockTransport(handler),
    )
    provider = LlamaCppTutorModel(settings, client=client)

    result = await provider.generate([{"role": "user", "content": "Hallo"}])

    assert "spoken_reply" in result
    assert captured_request is not None
    assert captured_request.url.path == "/v1/chat/completions"
    assert captured_request.headers["Authorization"] == "Bearer local-secret"
    await client.aclose()


async def test_readiness_reports_unavailable_without_raising() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(503)

    settings = Settings(_env_file=None)
    client = httpx.AsyncClient(
        base_url=settings.resolved_llm_base_url,
        transport=httpx.MockTransport(handler),
    )
    provider = LlamaCppTutorModel(settings, client=client)

    readiness = await provider.check_readiness()

    assert readiness.ready is False
    await client.aclose()
