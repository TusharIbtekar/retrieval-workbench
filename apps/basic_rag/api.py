"""FastAPI app for the basic RAG pipeline."""

from fastapi import FastAPI

from apps.basic_rag.pipeline import BasicRAGPipeline
from apps.basic_rag.schemas import (
    HealthResponse,
    IngestRequest,
    IngestResponse,
    QueryRequest,
    QueryResponse,
    SourceInfo,
)

app = FastAPI(title="Basic RAG", description="Vector search → Claude generation")
pipeline = BasicRAGPipeline()


@app.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse(status="ok", chunks_in_store=pipeline.store.count())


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
