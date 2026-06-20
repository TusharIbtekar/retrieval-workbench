"""FastAPI app for the hybrid RAG pipeline."""

from fastapi import FastAPI

from apps.basic_rag.schemas import (
    HealthResponse,
    IngestRequest,
    IngestResponse,
    QueryRequest,
    QueryResponse,
    SourceInfo,
)
from apps.hybrid_rag.pipeline import HybridRAGPipeline

app = FastAPI(title="Hybrid RAG", description="BM25 + vector search with RRF → Claude generation")
pipeline = HybridRAGPipeline()


@app.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse(status="ok", chunks_in_store=pipeline.vector_store.count())


@app.post("/ingest", response_model=IngestResponse)
def ingest(request: IngestRequest):
    count = pipeline.ingest(request.docs_dir)
    return IngestResponse(chunks_ingested=count, message=f"Ingested {count} chunks")


@app.post("/query", response_model=QueryResponse)
def query(request: QueryRequest):
    result = pipeline.query(request.question, top_k=request.top_k)
    return QueryResponse(
        answer=result["answer"],
        sources=[SourceInfo(**s) for s in result["sources"]],
        debug=result["debug"],
    )
