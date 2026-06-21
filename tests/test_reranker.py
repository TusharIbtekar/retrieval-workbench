"""Tests for the cross-encoder reranker."""

import pytest

from core.models import Chunk, RetrievalResult
from core.reranking.cross_encoder import CrossEncoderReranker


def _result(chunk_id: str, content: str, score: float = 0.0) -> RetrievalResult:
    return RetrievalResult(
        chunk=Chunk(id=chunk_id, document_id="doc", content=content, metadata={}),
        score=score,
        method="vector",
    )


@pytest.fixture(scope="module")
def reranker():
    return CrossEncoderReranker(device="cpu")


def test_rerank_empty_returns_empty(reranker):
    assert reranker.rerank("anything", []) == []


def test_rerank_promotes_relevant_chunk(reranker):
    # The relevant chunk is deliberately placed last in the input order.
    results = [
        _result("c1", "Bananas are a good source of potassium."),
        _result("c2", "The Eiffel Tower is located in Paris, France."),
        _result(
            "c3",
            "To process a refund, open the order, click Refund, and confirm the amount.",
        ),
    ]
    reranked = reranker.rerank("How do I issue a refund for an order?", results, top_k=3)

    assert reranked[0].chunk.id == "c3"
    assert all(r.method == "rerank" for r in reranked)


def test_rerank_respects_top_k(reranker):
    results = [_result(f"c{i}", f"document number {i}") for i in range(5)]
    reranked = reranker.rerank("document", results, top_k=2)
    assert len(reranked) == 2
