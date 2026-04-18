"""Lightweight smoke tests — no database writes required."""

from fastapi.testclient import TestClient

from app.main import app


def test_health():
    c = TestClient(app)
    r = c.get("/health")
    assert r.status_code == 200
    assert r.json().get("status") == "ok"


def test_root_lists_routes():
    c = TestClient(app)
    r = c.get("/")
    assert r.status_code == 200
    body = r.json()
    assert isinstance(body, dict)
    assert "login" in body
