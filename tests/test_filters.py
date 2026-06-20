"""Tests for metadata filtering."""

import pytest

from core.chunking.markdown import make_markdown_chunker
from core.models import Document
from core.retrieval.embeddings import EmbeddingModel
from core.retrieval.filters import build_where_filter
from core.retrieval.vector_store import ChromaVectorStore


def test_build_single_filter():
    where = build_where_filter(source_file="payments.md")
    assert where == {"source_file": {"$eq": "payments.md"}}


def test_build_multiple_filters():
    where = build_where_filter(source_file="payments.md", heading="Overview")
    assert "$and" in where
    assert len(where["$and"]) == 2


def test_build_no_filters():
    assert build_where_filter() is None


def test_build_extra_filters():
    where = build_where_filter(chunker="markdown")
    assert where == {"chunker": {"$eq": "markdown"}}


@pytest.fixture
def embedding_model():
    return EmbeddingModel(device="cpu")


@pytest.fixture
def store_with_docs(embedding_model):
    """Vector store with markdown-chunked docs from two different source files."""
    store = ChromaVectorStore(collection_name="test_filters", embedding_model=embedding_model)
    chunk = make_markdown_chunker(chunk_size=300, overlap=0)

    doc1 = Document(
        id="payments",
        title="Payments",
        content="# Payments\n\n## Overview\n\nPayment processing via Stripe.\n\n"
        "## Security\n\nPCI DSS compliance required for all transactions.",
        metadata={"source_file": "payments.md"},
    )
    doc2 = Document(
        id="fitness",
        title="Fitness",
        content="# Fitness\n\n## Overview\n\nWorkout tracking for running and cycling.\n\n"
        "## Metrics\n\nHeart rate and calories burned monitoring.",
        metadata={"source_file": "fitness.md"},
    )

    chunks = chunk(doc1) + chunk(doc2)
    store.add_chunks(chunks)
    return store


def test_filter_by_source_file(store_with_docs):
    where = build_where_filter(source_file="payments.md")
    results = store_with_docs.search("overview", where=where)
    assert all(r.chunk.metadata["source_file"] == "payments.md" for r in results)


def test_filter_excludes_other_files(store_with_docs):
    where = build_where_filter(source_file="fitness.md")
    results = store_with_docs.search("payment Stripe PCI", where=where)
    # Should only return fitness chunks, even though query is about payments
    assert all(r.chunk.metadata["source_file"] == "fitness.md" for r in results)


def test_no_filter_returns_both(store_with_docs):
    results = store_with_docs.search("overview", top_k=10)
    sources = {r.chunk.metadata["source_file"] for r in results}
    assert len(sources) == 2
