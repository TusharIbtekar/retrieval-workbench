"""Tests for the basic RAG FastAPI app."""

from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from apps.basic_rag.api import app, pipeline


@pytest.fixture
def client():
    return TestClient(app)


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "chunks_in_store" in data


def test_ingest(client, tmp_path):
    (tmp_path / "doc.md").write_text("# Test Doc\nSome content about testing.")
    resp = client.post("/ingest", json={"docs_dir": str(tmp_path)})
    assert resp.status_code == 200
    data = resp.json()
    assert data["chunks_ingested"] > 0


def test_query_with_mocked_llm(client, tmp_path):
    # Ingest a doc first
    (tmp_path / "payments.md").write_text(
        "# Payments\nThe payment system uses Stripe for credit card processing. "
        "It supports Apple Pay and Google Pay." * 5
    )
    client.post("/ingest", json={"docs_dir": str(tmp_path)})

    with patch.object(pipeline.llm, "generate", return_value="Stripe handles payments."):
        resp = client.post("/query", json={"question": "How are payments processed?"})

    assert resp.status_code == 200
    data = resp.json()
    assert data["answer"] == "Stripe handles payments."
    assert len(data["sources"]) > 0
    assert "score" in data["sources"][0]


def test_query_validation(client):
    resp = client.post("/query", json={})
    assert resp.status_code == 422
