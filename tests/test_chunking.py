"""Tests for chunking strategies."""

import pytest

from core.chunking.fixed import make_fixed_chunker
from core.chunking.recursive import make_recursive_chunker
from core.models import Document


def _make_doc(content: str, doc_id: str = "test-doc") -> Document:
    return Document(id=doc_id, title="Test", content=content, metadata={"source_file": "test.md"})


# --- Fixed-size chunker ---


class TestFixedChunker:
    def test_basic_chunking(self):
        doc = _make_doc("a" * 1000)
        chunk = make_fixed_chunker(chunk_size=200, overlap=0)
        chunks = chunk(doc)
        assert len(chunks) == 5
        assert all(len(c.content) == 200 for c in chunks)

    def test_overlap(self):
        doc = _make_doc("a" * 100 + "b" * 100 + "c" * 100)
        chunk = make_fixed_chunker(chunk_size=100, overlap=20)
        chunks = chunk(doc)
        assert len(chunks) >= 3
        assert chunks[0].content[-20:] == chunks[1].content[:20]

    def test_chunk_ids(self):
        doc = _make_doc("x" * 500, doc_id="my-doc")
        chunk = make_fixed_chunker(chunk_size=100, overlap=0)
        chunks = chunk(doc)
        assert chunks[0].id == "my-doc::chunk_0"
        assert chunks[1].id == "my-doc::chunk_1"
        assert all(c.document_id == "my-doc" for c in chunks)

    def test_metadata_preserved(self):
        doc = _make_doc("x" * 200)
        chunk = make_fixed_chunker(chunk_size=100, overlap=0)
        chunks = chunk(doc)
        for c in chunks:
            assert c.metadata["source_file"] == "test.md"
            assert c.metadata["chunker"] == "fixed"
            assert "chunk_index" in c.metadata

    def test_empty_document(self):
        chunk = make_fixed_chunker(chunk_size=100, overlap=0)
        assert chunk(_make_doc("   ")) == []

    def test_overlap_must_be_smaller_than_chunk_size(self):
        with pytest.raises(ValueError):
            make_fixed_chunker(chunk_size=100, overlap=100)

    def test_small_document_single_chunk(self):
        doc = _make_doc("Short text.")
        chunk = make_fixed_chunker(chunk_size=500, overlap=0)
        chunks = chunk(doc)
        assert len(chunks) == 1
        assert chunks[0].content == "Short text."


# --- Recursive chunker ---


class TestRecursiveChunker:
    def test_splits_on_paragraphs(self):
        paragraphs = ["Paragraph one. " * 10, "Paragraph two. " * 10, "Paragraph three. " * 10]
        doc = _make_doc("\n\n".join(paragraphs))
        chunk = make_recursive_chunker(chunk_size=200, overlap=0)
        chunks = chunk(doc)
        assert len(chunks) >= 3

    def test_respects_chunk_size(self):
        doc = _make_doc("Word " * 500)
        chunk = make_recursive_chunker(chunk_size=200, overlap=0)
        chunks = chunk(doc)
        for c in chunks:
            assert len(c.content) <= 200 + 50, f"Chunk too large: {len(c.content)} chars"

    def test_chunk_ids_and_metadata(self):
        doc = _make_doc("Hello world.\n\nSecond paragraph.\n\nThird paragraph.", doc_id="rec-doc")
        chunk = make_recursive_chunker(chunk_size=500, overlap=0)
        chunks = chunk(doc)
        assert all(c.document_id == "rec-doc" for c in chunks)
        assert all(c.metadata["chunker"] == "recursive" for c in chunks)

    def test_overlap_adds_context(self):
        para1 = "First paragraph content. " * 15
        para2 = "Second paragraph content. " * 15
        doc = _make_doc(para1 + "\n\n" + para2)
        chunk = make_recursive_chunker(chunk_size=300, overlap=30)
        chunks = chunk(doc)
        assert len(chunks) >= 2

    def test_empty_document(self):
        chunk = make_recursive_chunker(chunk_size=100, overlap=0)
        assert chunk(_make_doc("   ")) == []

    def test_handles_real_markdown(self):
        md = """# API Gateway

## Authentication

All API requests must pass through the authentication layer.
JWT tokens are issued by the identity service with RS256 signing.
Token validation happens at the gateway level.

## Rate Limiting

Rate limiting protects backend services from abuse.
Token bucket algorithm with per-user buckets.
Default limits: 1000 requests per minute for authenticated users.
"""
        doc = _make_doc(md)
        chunk = make_recursive_chunker(chunk_size=200, overlap=20)
        chunks = chunk(doc)
        assert len(chunks) >= 2
        combined = "".join(c.content for c in chunks)
        assert "Authentication" in combined
        assert "Rate Limiting" in combined
