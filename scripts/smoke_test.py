"""Exercise the local fake-provider runtime while all socket connections are denied."""

# ruff: noqa: E402 -- the repository-local backend path is added before app imports.

import re
import socket
import sys
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.core.config import Settings
from app.main import create_app
from app.providers.asr.fake import FakeAsrProvider
from app.providers.llm.fake import FakeTutorModel
from app.providers.tts.fake import FakeTtsProvider
from app.providers.vad.fake import FakeVadProvider

ORIGINAL_CONNECT = socket.socket.connect


def deny_external_network(active_socket: socket.socket, address: object) -> None:
    if isinstance(address, tuple) and address[0] in {"127.0.0.1", "::1", "localhost"}:
        ORIGINAL_CONNECT(active_socket, address)
        return
    raise AssertionError("The offline smoke test attempted an external network connection")


def verify_frontend_assets() -> None:
    index_path = ROOT / "frontend" / "dist" / "index.html"
    if not index_path.is_file():
        raise SystemExit("Frontend build is missing. Run `npm run build` first.")
    html = index_path.read_text(encoding="utf-8")
    asset_references = re.findall(r"(?:src|href)=[\"']([^\"']+)", html)
    external = [
        reference for reference in asset_references if reference.startswith(("http:", "https:"))
    ]
    if external:
        raise SystemExit(f"External frontend assets are not allowed: {external}")


def main() -> None:
    settings = Settings(
        _env_file=None,
        app_env="test",
        offline_mode=True,
        enable_telemetry=False,
        llm_provider="fake",
        asr_provider="fake",
        vad_provider="fake",
        tts_provider="fake",
        database_url="sqlite+aiosqlite:///:memory:",
    )
    app = create_app(
        settings,
        FakeTutorModel(),
        FakeAsrProvider(),
        FakeVadProvider(),
        FakeTtsProvider(),
    )
    with patch.object(socket.socket, "connect", deny_external_network), TestClient(app) as client:
        assert client.get("/api/v1/readiness").status_code == 200
        assert client.get("/api/v1/settings").status_code == 200
        session = client.post("/api/v1/sessions", json={"mode": "conversation"})
        response = client.post(
            "/api/v1/tutor/respond",
            json={
                "session_id": session.json()["id"],
                "message": "Wie bestelle ich im Restaurant?",
                "mode": "conversation",
                "scenario": "restaurant",
            },
        )
        assert response.status_code == 200
        assert response.json()["german"]
    verify_frontend_assets()
    print("Offline smoke test passed: no network sockets or external page assets were used.")


if __name__ == "__main__":
    main()
