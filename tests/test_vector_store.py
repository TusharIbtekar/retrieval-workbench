"""Tests for the vector store."""

import pytest

from core.chunking.fixed import make_fixed_chunker
from core.models import Chunk, Document
from core.retrieval.embeddings import EmbeddingModel
from core.retrieval.vector_store import ChromaVectorStore


@pytest.fixture
def embedding_model():
    """Shared embedding model instance (loads model once for all tests)."""
    return EmbeddingModel(device="cpu")


@pytest.fixture
def store(embedding_model):
    """In-memory vector store for testing."""
    return ChromaVectorStore(
        collection_name="test",
        embedding_model=embedding_model,
    )


@pytest.fixture
def sample_chunks():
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
    ]
    chunks = []
    for doc in docs:
        chunks.extend(chunk(doc))
    return chunks


def test_add_and_count(store, sample_chunks):
    assert store.count() == 0
    store.add_chunks(sample_chunks)
    assert store.count() == len(sample_chunks)


def test_search_returns_relevant_results(store, sample_chunks):
    store.add_chunks(sample_chunks)
    results = store.search("credit card payment processing", top_k=3)
    assert len(results) > 0
    assert results[0].score > 0
    assert "payment" in results[0].chunk.content.lower() or "credit" in results[0].chunk.content.lower()


def test_search_different_query_returns_different_top_result(store, sample_chunks):
    store.add_chunks(sample_chunks)
    payment_results = store.search("payment processing", top_k=1)
    fitness_results = store.search("workout tracking heart rate", top_k=1)
    assert payment_results[0].chunk.id != fitness_results[0].chunk.id


def test_search_respects_top_k(store, sample_chunks):
    store.add_chunks(sample_chunks)
    results = store.search("some query", top_k=2)
    assert len(results) <= 2


def test_reset_clears_store(store, sample_chunks):
    store.add_chunks(sample_chunks)
    assert store.count() > 0
    store.reset()
    assert store.count() == 0


def test_results_have_method_field(store, sample_chunks):
    store.add_chunks(sample_chunks)
    results = store.search("payment")
    assert all(r.method == "vector" for r in results)


def test_upsert_does_not_duplicate(store, sample_chunks):
    store.add_chunks(sample_chunks)
    count_before = store.count()
    store.add_chunks(sample_chunks)  # same IDs
    assert store.count() == count_before


def test_embedding_cache_hit_on_re_embed(store, sample_chunks, embedding_model):
    store.add_chunks(sample_chunks)
    cache_stats_after_first = embedding_model.cache.stats()

    # Embed the same texts again — should all be cache hits
    texts = [c.content for c in sample_chunks]
    embedding_model.embed(texts)
    cache_stats_after_second = embedding_model.cache.stats()

    new_hits = cache_stats_after_second["hits"] - cache_stats_after_first["hits"]
    assert new_hits == len(texts)
