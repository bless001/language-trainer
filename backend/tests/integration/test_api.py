from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.errors import LlmUnavailableError
from app.main import create_app
from app.providers.llm.base import ChatMessage, ProviderReadiness, TutorModel
from app.providers.llm.fake import FakeTutorModel


class UnavailableTutorModel(TutorModel):
    async def generate(self, messages: list[ChatMessage]) -> str:
        _ = messages
        raise LlmUnavailableError

    async def check_readiness(self) -> ProviderReadiness:
        return ProviderReadiness(ready=False, detail="test")


def test_health_and_readiness() -> None:
    app = create_app(Settings(_env_file=None, app_env="test"), FakeTutorModel())

    with TestClient(app) as client:
        health = client.get("/api/v1/health")
        readiness = client.get("/api/v1/readiness")

    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert readiness.status_code == 200
    assert readiness.json()["components"]["llm"] == "ready"


def test_text_tutor_endpoint_uses_shared_orchestrator() -> None:
    app = create_app(Settings(_env_file=None, app_env="test"), FakeTutorModel())

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/tutor/respond",
            json={
                "message": "How do I say I have lived here for two years?",
                "mode": "how_do_i_say",
                "cefr_level": "A2",
                "preferred_explanation_language": "en",
            },
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["german"] == "Ich wohne seit zwei Jahren hier."
    assert payload["examples"]
    assert payload["vocabulary"]


def test_invalid_request_is_not_sent_to_model() -> None:
    app = create_app(Settings(_env_file=None, app_env="test"), FakeTutorModel())

    with TestClient(app) as client:
        response = client.post("/api/v1/tutor/respond", json={"message": ""})

    assert response.status_code == 422


def test_unavailable_model_uses_stable_error_code() -> None:
    app = create_app(Settings(_env_file=None, app_env="test"), UnavailableTutorModel())

    with TestClient(app) as client:
        readiness = client.get("/api/v1/readiness")
        response = client.post("/api/v1/tutor/respond", json={"message": "Hallo"})

    assert readiness.status_code == 503
    assert readiness.json()["error_code"] == "LLM_UNAVAILABLE"
    assert response.status_code == 503
    assert response.json() == {
        "code": "LLM_UNAVAILABLE",
        "message": (
            "The local tutor model is unavailable. Check the local model server and try again."
        ),
    }
