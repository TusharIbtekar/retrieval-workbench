"""Tests for the basic RAG pipeline (mocks LLM, tests ingest→retrieve path)."""

from unittest.mock import MagicMock, patch

import pytest

from apps.basic_rag.pipeline import BasicRAGPipeline
from core.config import Settings


@pytest.fixture
def pipeline(tmp_path):
    """Pipeline with temp storage and no persistence."""
    settings = Settings(
        chroma_dir=str(tmp_path / "chroma"),
        cache_dir=str(tmp_path / "cache"),
        chunk_size=300,
        chunk_overlap=30,
    )
    return BasicRAGPipeline(settings=settings)


def test_ingest_creates_chunks(pipeline):
    count = pipeline.ingest("data/sample_docs")
    assert count > 0
    assert pipeline.store.count() == count


def test_retrieve_returns_results(pipeline):
    pipeline.ingest("data/sample_docs")
    results = pipeline.retrieve("payment processing credit cards")
    assert len(results) > 0
    assert results[0].score > 0


def test_retrieve_payment_query_finds_payment_content(pipeline):
    pipeline.ingest("data/sample_docs")
    results = pipeline.retrieve("payment processing", top_k=3)
    top_content = " ".join(r.chunk.content.lower() for r in results)
    assert "payment" in top_content or "transaction" in top_content


def test_retrieve_fitness_query_finds_fitness_content(pipeline):
    pipeline.ingest("data/sample_docs")
    results = pipeline.retrieve("workout tracking heart rate", top_k=3)
    top_content = " ".join(r.chunk.content.lower() for r in results)
    assert "workout" in top_content or "fitness" in top_content or "heart" in top_content


def test_query_returns_structured_output(pipeline):
    pipeline.ingest("data/sample_docs")

    with patch.object(pipeline.llm, "generate", return_value="Mocked answer about payments."):
        result = pipeline.query("What are the payment requirements?")

    assert "answer" in result
    assert "sources" in result
    assert "debug" in result
    assert result["answer"] == "Mocked answer about payments."
    assert len(result["sources"]) > 0
    assert result["sources"][0]["score"] > 0


def test_query_empty_store_returns_no_results(pipeline):
    result = pipeline.query("anything")
    assert result["answer"] == "No relevant documents found."
    assert result["sources"] == []
