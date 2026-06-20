"""Tests for BM25 retriever."""

from core.models import Chunk
from core.retrieval.bm25 import BM25Retriever


def _make_chunks() -> list[Chunk]:
    return [
        Chunk(
            id="payments::chunk_0",
            document_id="payments",
            content="The payment system processes credit cards through Stripe. "
            "It supports Apple Pay, Google Pay, and PayPal for digital wallet transactions.",
            metadata={"source_file": "payments.md"},
        ),
        Chunk(
            id="fitness::chunk_0",
            document_id="fitness",
            content="The fitness app tracks running, cycling, and swimming workouts. "
            "It monitors heart rate and calories burned during exercise.",
            metadata={"source_file": "fitness.md"},
        ),
        Chunk(
            id="gateway::chunk_0",
            document_id="gateway",
            content="The API gateway handles authentication using JWT tokens. "
            "Rate limiting uses a token bucket algorithm with per-user buckets.",
            metadata={"source_file": "gateway.md"},
        ),
    ]


def test_search_finds_relevant_chunk():
    bm25 = BM25Retriever()
    bm25.add_chunks(_make_chunks())
    results = bm25.search("credit card payment Stripe", top_k=3)
    assert results[0].chunk.id == "payments::chunk_0"


def test_search_different_queries():
    bm25 = BM25Retriever()
    bm25.add_chunks(_make_chunks())
    payment_results = bm25.search("payment processing", top_k=1)
    fitness_results = bm25.search("workout heart rate", top_k=1)
    assert payment_results[0].chunk.id != fitness_results[0].chunk.id


def test_search_returns_bm25_method():
    bm25 = BM25Retriever()
    bm25.add_chunks(_make_chunks())
    results = bm25.search("payment", top_k=1)
    assert results[0].method == "bm25"


def test_search_respects_top_k():
    bm25 = BM25Retriever()
    bm25.add_chunks(_make_chunks())
    results = bm25.search("payment", top_k=1)
    assert len(results) <= 1


def test_search_empty_index():
    bm25 = BM25Retriever()
    assert bm25.search("anything") == []


def test_reset():
    bm25 = BM25Retriever()
    bm25.add_chunks(_make_chunks())
    assert bm25.count() == 3
    bm25.reset()
    assert bm25.count() == 0
    assert bm25.search("payment") == []
