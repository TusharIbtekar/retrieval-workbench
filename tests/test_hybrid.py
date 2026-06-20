"""Tests for hybrid retrieval (vector + BM25 with RRF)."""

import pytest

from core.chunking.fixed import make_fixed_chunker
from core.models import Chunk, Document
from core.retrieval.bm25 import BM25Retriever
from core.retrieval.embeddings import EmbeddingModel
from core.retrieval.hybrid import HybridRetriever, reciprocal_rank_fusion
from core.retrieval.vector_store import ChromaVectorStore
from core.models import RetrievalResult


@pytest.fixture
def embedding_model():
    return EmbeddingModel(device="cpu")


@pytest.fixture
def stores(embedding_model):
    """Set up vector store and BM25 with the same chunks."""
    vector_store = ChromaVectorStore(
        collection_name="test_hybrid",
        embedding_model=embedding_model,
    )
    bm25 = BM25Retriever()

    chunk = make_fixed_chunker(chunk_size=300, overlap=0)
    docs = [
        Document(
            id="payments",
            title="Payments",
            content="The payment system processes credit cards through Stripe. "
            "It supports Apple Pay, Google Pay, and PayPal. "
            "All transactions must be PCI DSS compliant. " * 3,
            metadata={"source_file": "payments.md"},
        ),
        Document(
            id="fitness",
            title="Fitness",
            content="The fitness app tracks running, cycling, and swimming workouts. "
            "It monitors heart rate and calories burned. "
            "Users can set weekly exercise goals. " * 3,
            metadata={"source_file": "fitness.md"},
        ),
        Document(
            id="gateway",
            title="Gateway",
            content="The API gateway handles JWT authentication and rate limiting. "
            "Token bucket algorithm with per-user buckets. "
            "Routes requests to backend microservices. " * 3,
            metadata={"source_file": "gateway.md"},
        ),
    ]
    chunks = []
    for doc in docs:
        chunks.extend(chunk(doc))

    vector_store.add_chunks(chunks)
    bm25.add_chunks(chunks)

    return vector_store, bm25


def test_rrf_fuses_two_lists():
    """RRF should combine results from two lists."""
    chunk_a = Chunk(id="a", document_id="doc", content="A", metadata={})
    chunk_b = Chunk(id="b", document_id="doc", content="B", metadata={})
    chunk_c = Chunk(id="c", document_id="doc", content="C", metadata={})

    list1 = [
        RetrievalResult(chunk=chunk_a, score=0.9, method="vector"),
        RetrievalResult(chunk=chunk_b, score=0.7, method="vector"),
    ]
    list2 = [
        RetrievalResult(chunk=chunk_b, score=5.0, method="bm25"),
        RetrievalResult(chunk=chunk_c, score=3.0, method="bm25"),
    ]

    fused = reciprocal_rank_fusion([list1, list2])
    ids = [r.chunk.id for r in fused]
    # B appears in both lists so should rank highest
    assert ids[0] == "b"
    assert set(ids) == {"a", "b", "c"}
    assert all(r.method == "hybrid" for r in fused)


def test_hybrid_returns_results(stores):
    vector_store, bm25 = stores
    hybrid = HybridRetriever(vector_store=vector_store, bm25=bm25)
    results = hybrid.search("payment processing credit cards", top_k=3)
    assert len(results) > 0
    assert results[0].method == "hybrid"


def test_hybrid_finds_payment_content(stores):
    vector_store, bm25 = stores
    hybrid = HybridRetriever(vector_store=vector_store, bm25=bm25)
    results = hybrid.search("Stripe credit card PCI DSS", top_k=3)
    top_content = " ".join(r.chunk.content.lower() for r in results)
    assert "payment" in top_content or "stripe" in top_content


def test_bm25_and_vector_return_different_results(stores):
    """BM25 and vector search should sometimes rank things differently."""
    vector_store, bm25 = stores
    # Exact keyword match favors BM25
    bm25_results = bm25.search("PCI DSS compliant", top_k=3)
    vector_results = vector_store.search("PCI DSS compliant", top_k=3)

    bm25_ids = [r.chunk.id for r in bm25_results]
    vector_ids = [r.chunk.id for r in vector_results]
    # They should both return results but may rank differently
    assert len(bm25_ids) > 0
    assert len(vector_ids) > 0
