"""Tests for extractive context compression."""

import pytest

from core.generation.compression import ContextCompressor, _split_sentences
from core.models import Chunk, RetrievalResult
from core.retrieval.embeddings import EmbeddingModel


def _result(chunk_id: str, content: str) -> RetrievalResult:
    return RetrievalResult(
        chunk=Chunk(id=chunk_id, document_id="doc", content=content, metadata={}),
        score=0.5,
        method="vector",
    )


@pytest.fixture(scope="module")
def compressor():
    return ContextCompressor(embedding_model=EmbeddingModel(device="cpu"))


def test_split_sentences():
    assert _split_sentences("One. Two! Three?") == ["One.", "Two!", "Three?"]
    assert _split_sentences("") == []


def test_compress_drops_irrelevant_chunk(compressor):
    relevant = _result(
        "c1",
        "To request a refund, open the order and click the Refund button. "
        "Refunds are processed back to the original payment method within five days.",
    )
    irrelevant = _result(
        "c2",
        "Mount Everest is the tallest mountain on Earth. "
        "It sits on the border between Nepal and Tibet.",
    )

    compressed = compressor.compress("How do I get a refund?", [relevant, irrelevant])

    kept_ids = {r.chunk.id for r in compressed}
    assert "c1" in kept_ids
    assert "c2" not in kept_ids
    assert all(r.method == "compressed" for r in compressed)


def test_compress_trims_within_chunk(compressor):
    mixed = _result(
        "c1",
        "Our office cat is named Whiskers. "
        "To reset your password, go to Settings and click Reset Password. "
        "The cafeteria serves lunch at noon.",
    )
    compressed = compressor.compress("How do I reset my password?", [mixed])

    assert len(compressed) == 1
    content = compressed[0].chunk.content.lower()
    assert "password" in content
    # The cat/cafeteria sentences should be trimmed away.
    assert "whiskers" not in content


def test_compress_empty_returns_empty(compressor):
    assert compressor.compress("anything", []) == []
