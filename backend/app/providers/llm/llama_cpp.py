from typing import Any, cast

import httpx

from app.core.config import Settings
from app.core.errors import LlmInvalidResponseError, LlmUnavailableError
from app.providers.llm.base import ChatMessage, ProviderReadiness, TutorModel


class LlamaCppTutorModel(TutorModel):
    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None) -> None:
        self._settings = settings
        self._owns_client = client is None
        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        if settings.llm_api_key:
            headers["Authorization"] = f"Bearer {settings.llm_api_key}"
        self._request_headers = headers
        timeout = httpx.Timeout(
            settings.llm_timeout_seconds,
            connect=settings.llm_connect_timeout_seconds,
        )
        self._client = client or httpx.AsyncClient(
            base_url=settings.resolved_llm_base_url,
            headers=headers,
            timeout=timeout,
            verify=settings.llm_verify_ssl,
        )

    async def generate(self, messages: list[ChatMessage]) -> str:
        payload = {
            "model": self._settings.llm_model_name,
            "messages": messages,
            "temperature": self._settings.llm_temperature,
            "top_p": self._settings.llm_top_p,
            "max_tokens": self._settings.llm_max_output_tokens,
            "response_format": {"type": "json_object"},
        }
        try:
            response = await self._client.post(
                "/v1/chat/completions",
                json=payload,
                headers=self._request_headers,
            )
            response.raise_for_status()
        except (httpx.HTTPError, OSError) as exc:
            raise LlmUnavailableError from exc

        try:
            data = cast(dict[str, Any], response.json())
            choices = cast(list[dict[str, Any]], data["choices"])
            message = cast(dict[str, Any], choices[0]["message"])
            content = message["content"]
            if not isinstance(content, str) or not content.strip():
                raise ValueError("empty model content")
            return content
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise LlmInvalidResponseError from exc

    async def check_readiness(self) -> ProviderReadiness:
        try:
            response = await self._client.get("/v1/models", headers=self._request_headers)
            response.raise_for_status()
            return ProviderReadiness(ready=True)
        except (httpx.HTTPError, OSError) as exc:
            return ProviderReadiness(ready=False, detail=type(exc).__name__)

    async def close(self) -> None:
        if self._owns_client:
            await self._client.aclose()
