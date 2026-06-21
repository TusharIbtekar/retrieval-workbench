"""Tests for the advanced RAG pipeline (mocks LLM calls, runs retrieve/rerank/compress for real)."""

from unittest.mock import patch

import pytest

from apps.advanced_rag.pipeline import AdvancedRAGPipeline
from core.config import Settings


@pytest.fixture(scope="module")
def pipeline(tmp_path_factory):
    """Pipeline with temp storage; sample docs ingested once for the module."""
    tmp_path = tmp_path_factory.mktemp("advanced")
    settings = Settings(
        chroma_dir=str(tmp_path / "chroma"),
        cache_dir=str(tmp_path / "cache"),
        chunk_size=300,
        chunk_overlap=30,
        rerank_fetch_k=10,
    )
    p = AdvancedRAGPipeline(settings=settings)
    p.ingest("data/sample_docs")
    return p


def _mock_llm(p):
    """Patch the shared LLM: complete() drives rewrite + multi-query, generate() the answer."""
    complete = patch.object(
        p.llm,
        "complete",
        return_value="payment requirements\nrefund policy\npayment processing",
    )
    generate = patch.object(p.llm, "generate", return_value="Mocked answer about payments.")
    return complete, generate


def test_ingest_populated_both_indexes(pipeline):
    assert pipeline.vector_store.count() > 0
    assert pipeline.bm25.count() == pipeline.vector_store.count()


def test_query_returns_structured_output(pipeline):
    complete, generate = _mock_llm(pipeline)
    with complete, generate:
        result = pipeline.query("What are the payment requirements?")

    assert result["answer"] == "Mocked answer about payments."
    assert len(result["sources"]) > 0
    assert result["sources"][0]["rerank_score"] is not None


def test_query_debug_exposes_all_stages(pipeline):
    complete, generate = _mock_llm(pipeline)
    with complete, generate:
        result = pipeline.query("What are the payment requirements?")

    debug = result["debug"]
    for key in (
        "rewritten_query",
        "query_variants",
        "candidates_before_rerank",
        "reranked",
        "compressed_chunks",
    ):
        assert key in debug

    assert debug["rewritten_query"] == "payment requirements"
    assert "refund policy" in debug["query_variants"]
    assert debug["candidates_before_rerank"] > 0


def test_query_empty_store_returns_no_results(tmp_path):
    settings = Settings(
        chroma_dir=str(tmp_path / "chroma"),
        cache_dir=str(tmp_path / "cache"),
    )
    p = AdvancedRAGPipeline(settings=settings)
    complete, _ = _mock_llm(p)
    with complete:
        result = p.query("anything at all")

    assert result["answer"] == "No relevant documents found."
    assert result["sources"] == []
