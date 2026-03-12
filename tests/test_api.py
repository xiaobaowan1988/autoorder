"""Tests for the FastAPI routes (non-LLM paths)."""

import pytest
from fastapi.testclient import TestClient

from autoorder.api.app import create_app

app = create_app()
client = TestClient(app)


def test_health():
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_clear_session():
    resp = client.delete("/api/v1/chat/nonexistent")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
