"""FastAPI app for the advanced RAG pipeline."""

from fastapi import FastAPI

from apps.advanced_rag.pipeline import AdvancedRAGPipeline
from apps.advanced_rag.schemas import (
    HealthResponse,
    IngestRequest,
    IngestResponse,
    QueryRequest,
    QueryResponse,
    SourceInfo,
)

app = FastAPI(
    title="Advanced RAG",
    description="query rewrite + multi-query + rerank + compress → Claude generation",
)
pipeline = AdvancedRAGPipeline()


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
