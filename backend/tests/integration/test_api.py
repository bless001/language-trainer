from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.errors import LlmUnavailableError
from app.main import create_app
from app.providers.llm.base import ChatMessage, ProviderReadiness, TutorModel
from app.providers.llm.fake import FakeTutorModel


def isolated_settings() -> Settings:
    return Settings(
        _env_file=None,
        app_env="test",
        database_url="sqlite+aiosqlite:///:memory:",
    )


def test_settings_and_conversations_survive_restart(tmp_path: Path) -> None:
    database_url = f"sqlite+aiosqlite:///{(tmp_path / 'restart.db').as_posix()}"
    settings = Settings(_env_file=None, app_env="test", database_url=database_url)
    first_app = create_app(settings, FakeTutorModel())

    with TestClient(first_app) as client:
        defaults = client.get("/api/v1/settings")
        updated = client.patch(
            "/api/v1/settings",
            json={
                "cefr_level": "B1",
                "correction_intensity": "strict",
                "preferred_speaking_rate": 0.84,
            },
        )
        created = client.post(
            "/api/v1/sessions", json={"mode": "conversation", "scenario": "doctor"}
        )
        session_id = created.json()["id"]
        tutor_response = client.post(
            "/api/v1/tutor/respond",
            json={
                "session_id": session_id,
                "message": "Wie kann ich einen Termin machen?",
                "mode": "conversation",
                "cefr_level": "B1",
            },
        )

    assert defaults.json()["cefr_level"] == "A2"
    assert updated.json()["correction_intensity"] == "strict"
    assert created.status_code == 201
    assert tutor_response.status_code == 200

    restarted_app = create_app(settings, FakeTutorModel())
    with TestClient(restarted_app) as client:
        persisted_settings = client.get("/api/v1/settings")
        persisted_session = client.get(f"/api/v1/sessions/{session_id}")
        persisted_turns = client.get(f"/api/v1/sessions/{session_id}/turns")

    assert persisted_settings.json()["cefr_level"] == "B1"
    assert persisted_settings.json()["preferred_speaking_rate"] == 0.84
    assert persisted_session.json()["scenario"] == "doctor"
    turns = persisted_turns.json()
    assert [turn["speaker"] for turn in turns] == ["learner", "tutor"]
    assert turns[0]["transcript"] == "Wie kann ich einen Termin machen?"
    assert turns[1]["display_payload_json"]["german"] == ("Ich wohne seit zwei Jahren hier.")
    assert turns[1]["spoken_text"]
    assert turns[1]["latency_llm_ms"] is not None


class UnavailableTutorModel(TutorModel):
    async def generate(self, messages: list[ChatMessage]) -> str:
        _ = messages
        raise LlmUnavailableError

    async def check_readiness(self) -> ProviderReadiness:
        return ProviderReadiness(ready=False, detail="test")


class CapturingTutorModel(FakeTutorModel):
    def __init__(self) -> None:
        self.calls: list[list[ChatMessage]] = []

    async def generate(self, messages: list[ChatMessage]) -> str:
        self.calls.append(messages)
        return await super().generate(messages)


def test_health_and_readiness() -> None:
    app = create_app(isolated_settings(), FakeTutorModel())

    with TestClient(app) as client:
        health = client.get("/api/v1/health")
        readiness = client.get("/api/v1/readiness")

    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert readiness.status_code == 200
    assert readiness.json()["components"]["llm"] == "ready"


def test_development_diagnostics_are_non_sensitive_and_requests_are_correlated() -> None:
    settings = isolated_settings()
    settings.llm_base_url = "http://local-user:local-secret@localhost:8080/v1?token=hidden"
    app = create_app(settings, FakeTutorModel())

    with TestClient(app) as client:
        response = client.get(
            "/api/v1/diagnostics", headers={"X-Correlation-ID": "local-test-request"}
        )

    assert response.status_code == 200
    assert response.headers["X-Correlation-ID"] == "local-test-request"
    payload = response.json()
    assert payload["offline_mode"] is True
    assert payload["sample_rate"] == 16_000
    assert set(payload["providers"]) == {"llm", "asr", "vad", "tts"}
    assert "api_key" not in response.text.lower()
    assert payload["providers"]["llm"]["execution"] == "http://localhost:8080"
    assert "local-secret" not in response.text
    assert "hidden" not in response.text

    with TestClient(app) as client:
        regenerated = client.get(
            "/api/v1/health", headers={"X-Correlation-ID": "unsafe request id"}
        )

    assert regenerated.status_code == 200
    assert regenerated.headers["X-Correlation-ID"] != "unsafe request id"


def test_production_diagnostics_are_not_exposed() -> None:
    settings = Settings(
        _env_file=None,
        app_env="production",
        database_url="sqlite+aiosqlite:///:memory:",
    )
    app = create_app(settings, FakeTutorModel())

    with TestClient(app) as client:
        response = client.get("/api/v1/diagnostics")

    assert response.status_code == 404


def test_text_tutor_endpoint_uses_shared_orchestrator() -> None:
    app = create_app(isolated_settings(), FakeTutorModel())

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


def test_saved_profile_and_recent_database_turns_are_added_to_prompt() -> None:
    model = CapturingTutorModel()
    app = create_app(
        Settings(
            _env_file=None,
            app_env="test",
            database_url="sqlite+aiosqlite:///:memory:",
        ),
        model,
    )

    with TestClient(app) as client:
        client.patch("/api/v1/settings", json={"correction_intensity": "strict"})
        session_id = client.post("/api/v1/sessions", json={"mode": "correct_german"}).json()["id"]
        client.post(
            "/api/v1/tutor/respond",
            json={
                "session_id": session_id,
                "message": "Gestern ich habe meine Freundin getroffen.",
                "mode": "correct_german",
            },
        )
        client.post(
            "/api/v1/tutor/respond",
            json={
                "session_id": session_id,
                "message": "Warum steht habe an Position zwei?",
                "mode": "correct_german",
            },
        )

    assert len(model.calls) == 2
    first_prompt = model.calls[0][-1]["content"]
    assert '"correction_intensity": "strict"' in first_prompt
    second_call_contents = [message["content"] for message in model.calls[1]]
    assert "Gestern ich habe meine Freundin getroffen." in second_call_contents
    assert "Ich wohne seit zwei Jahren hier." in second_call_contents


def test_invalid_request_is_not_sent_to_model() -> None:
    app = create_app(isolated_settings(), FakeTutorModel())

    with TestClient(app) as client:
        response = client.post("/api/v1/tutor/respond", json={"message": ""})

    assert response.status_code == 422


def test_unavailable_model_uses_stable_error_code() -> None:
    app = create_app(isolated_settings(), UnavailableTutorModel())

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
