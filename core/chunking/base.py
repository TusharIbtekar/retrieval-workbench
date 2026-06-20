"""Chunking protocol — all chunkers match this callable signature."""

from typing import Protocol

from core.models import Chunk, Document


class Chunker(Protocol):
    """Protocol for chunker callables: (document) -> list[Chunk]."""

    def __call__(self, document: Document) -> list[Chunk]: ...
