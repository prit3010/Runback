"""CORS headers for the web UI's direct-to-backend SSE connection."""
from __future__ import annotations

from fastapi.testclient import TestClient
from runback_server.main import app


def test_local_web_origin_is_allowed() -> None:
    client = TestClient(app)
    resp = client.get("/api/runs", headers={"origin": "http://localhost:3000"})
    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") == "http://localhost:3000"


def test_preflight_allows_get_from_local_web_origin() -> None:
    client = TestClient(app)
    resp = client.options(
        "/api/runs/run_x/events",
        headers={
            "origin": "http://127.0.0.1:3000",
            "access-control-request-method": "GET",
        },
    )
    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") == "http://127.0.0.1:3000"
