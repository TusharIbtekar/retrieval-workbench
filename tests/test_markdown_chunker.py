"""Tests for the markdown chunker."""

import pytest

from core.chunking.markdown import make_markdown_chunker
from core.models import Document


def _make_doc(content: str, doc_id: str = "test-doc") -> Document:
    return Document(id=doc_id, title="Test", content=content, metadata={"source_file": "test.md"})


def test_splits_on_headings():
    md = """# Title

Intro paragraph.

## Section One

Content for section one.

## Section Two

Content for section two.
"""
    chunk = make_markdown_chunker(chunk_size=500, overlap=0)
    chunks = chunk(_make_doc(md))
    headings = [c.metadata["heading"] for c in chunks]
    assert "Section One" in headings
    assert "Section Two" in headings


def test_preserves_parent_heading():
    md = """# Title

## Authentication

Auth overview.

### JWT Tokens

JWT details here.

### API Keys

API key details here.

## Rate Limiting

Rate limit details.
"""
    chunk = make_markdown_chunker(chunk_size=500, overlap=0)
    chunks = chunk(_make_doc(md))

    jwt_chunk = next(c for c in chunks if c.metadata["heading"] == "JWT Tokens")
    assert jwt_chunk.metadata["parent_heading"] == "Authentication"

    apikey_chunk = next(c for c in chunks if c.metadata["heading"] == "API Keys")
    assert apikey_chunk.metadata["parent_heading"] == "Authentication"

    rate_chunk = next(c for c in chunks if c.metadata["heading"] == "Rate Limiting")
    assert rate_chunk.metadata["parent_heading"] == "Title"


def test_handles_preamble_before_headings():
    md = """Some text before any heading.

# Title

Section content.
"""
    chunk = make_markdown_chunker(chunk_size=500, overlap=0)
    chunks = chunk(_make_doc(md))
    assert any("Some text before" in c.content for c in chunks)


def test_splits_long_sections():
    long_section = "This is a long paragraph. " * 50
    md = f"""# Title

## Long Section

{long_section}
"""
    chunk = make_markdown_chunker(chunk_size=200, overlap=0)
    chunks = chunk(_make_doc(md))
    long_chunks = [c for c in chunks if c.metadata["heading"] == "Long Section"]
    assert len(long_chunks) > 1


def test_metadata_includes_chunker_type():
    md = "# Title\n\nSome content."
    chunk = make_markdown_chunker(chunk_size=500, overlap=0)
    chunks = chunk(_make_doc(md))
    assert all(c.metadata["chunker"] == "markdown" for c in chunks)


def test_empty_document():
    chunk = make_markdown_chunker(chunk_size=500, overlap=0)
    assert chunk(_make_doc("   ")) == []


def test_no_headings():
    chunk = make_markdown_chunker(chunk_size=500, overlap=0)
    chunks = chunk(_make_doc("Just plain text without any headings."))
    assert len(chunks) == 1
    assert chunks[0].metadata["heading"] == ""


def test_chunk_ids():
    md = "# Title\n\n## A\n\nContent A.\n\n## B\n\nContent B."
    chunk = make_markdown_chunker(chunk_size=500, overlap=0)
    chunks = chunk(_make_doc(md, doc_id="my-doc"))
    for i, c in enumerate(chunks):
        assert c.id == f"my-doc::chunk_{i}"
        assert c.document_id == "my-doc"


def test_with_real_sample_doc():
    """Test against a realistic document structure."""
    md = """# API Gateway Technical Design

## Overview

The API gateway is the single entry point for all client-facing traffic.

## Authentication and Authorization

All API requests must pass through the authentication layer.

### Token Validation

JWT tokens issued by the identity service with RS256 signing.
Token validation happens at the gateway level.

### API Keys

Third-party integrations use API keys with scoped permissions.
Keys are hashed and stored in PostgreSQL.

## Rate Limiting

Rate limiting protects backend services from abuse.

### Strategy

Token bucket algorithm with per-user and per-endpoint buckets.
Default limits: 1000 requests per minute for authenticated users.
"""
    chunk = make_markdown_chunker(chunk_size=300, overlap=0)
    chunks = chunk(_make_doc(md))

    # Should have multiple chunks covering different sections
    all_headings = {c.metadata["heading"] for c in chunks}
    assert "Token Validation" in all_headings
    assert "Rate Limiting" in all_headings

    # Token Validation's parent should be Authentication and Authorization
    tv_chunk = next(c for c in chunks if c.metadata["heading"] == "Token Validation")
    assert tv_chunk.metadata["parent_heading"] == "Authentication and Authorization"
