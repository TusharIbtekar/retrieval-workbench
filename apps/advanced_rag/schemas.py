"""Request/response models for the advanced RAG API."""

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    question: str = Field(description="The question to ask")
    top_k: int = Field(default=5, description="Number of chunks to keep after reranking")


class SourceInfo(BaseModel):
    chunk_id: str
    source_file: str
    score: float = Field(description="Fused (RRF) retrieval score")
    rerank_score: float = Field(description="Cross-encoder rerank score")
    preview: str


class QueryResponse(BaseModel):
    answer: str
    sources: list[SourceInfo]
    debug: dict = Field(default_factory=dict)


class IngestRequest(BaseModel):
    docs_dir: str = Field(default="data/sample_docs", description="Directory of documents to ingest")


class IngestResponse(BaseModel):
    chunks_ingested: int
    message: str


class HealthResponse(BaseModel):
    status: str
    chunks_in_store: int
