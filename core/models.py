"""Core data models used across all pipeline stages."""

from pydantic import BaseModel, Field


class Document(BaseModel):
    """A loaded document before chunking."""

    id: str = Field(description="Unique identifier, typically the filename")
    title: str = Field(default="", description="Extracted from first # heading, if any")
    content: str = Field(description="Full text content")
    metadata: dict = Field(default_factory=dict, description="Source file, size, etc.")


class Chunk(BaseModel):
    """A piece of a document, ready for embedding and retrieval."""

    id: str = Field(description="Unique chunk ID: {doc_id}::chunk_{index}")
    document_id: str = Field(description="Parent document ID")
    content: str = Field(description="The chunk text")
    metadata: dict = Field(default_factory=dict, description="Inherited doc metadata + chunk-specific")


class RetrievalResult(BaseModel):
    """A chunk returned by a retriever, with a relevance score."""

    chunk: Chunk
    score: float = Field(description="Relevance score (higher = more relevant)")
    method: str = Field(default="vector", description="Retrieval method that produced this result")
