"""Hybrid RAG pipeline: BM25 + vector search with RRF → Claude generation."""

from pathlib import Path

from core.chunking.recursive import make_recursive_chunker
from core.config import Settings
from core.generation.llm import ClaudeLLM
from core.ingestion.loader import load_directory
from core.logging import get_logger
from core.models import Chunk, RetrievalResult
from core.retrieval.bm25 import BM25Retriever
from core.retrieval.hybrid import HybridRetriever
from core.retrieval.vector_store import ChromaVectorStore

logger = get_logger(__name__)

CONFIG_PATH = Path(__file__).parent / "config.yaml"


class HybridRAGPipeline:
    """Three-stage pipeline: ingest → hybrid retrieve → generate."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or Settings.from_yaml(CONFIG_PATH)
        self.vector_store = ChromaVectorStore(
            collection_name="hybrid_rag",
            persist_dir=str(self.settings.chroma_dir),
        )
        self.bm25 = BM25Retriever()
        self.hybrid = HybridRetriever(
            vector_store=self.vector_store,
            bm25=self.bm25,
        )
        self.llm = ClaudeLLM(model_name=self.settings.llm_model)
        self._chunker = make_recursive_chunker(
            chunk_size=self.settings.chunk_size,
            overlap=self.settings.chunk_overlap,
        )
        self._chunks: list[Chunk] = []

    def ingest(self, docs_dir: str) -> int:
        """Load, chunk, and store documents in both vector store and BM25 index."""
        documents = load_directory(docs_dir)
        self._chunks = []
        for doc in documents:
            self._chunks.extend(self._chunker(doc))

        self.vector_store.add_chunks(self._chunks)
        self.bm25.add_chunks(self._chunks)
        logger.info(f"Ingested {len(documents)} docs → {len(self._chunks)} chunks (vector + BM25)")
        return len(self._chunks)

    def retrieve(self, query: str, top_k: int | None = None) -> list[RetrievalResult]:
        """Hybrid retrieval: vector + BM25 fused with RRF."""
        top_k = top_k or self.settings.top_k
        return self.hybrid.search(query, top_k=top_k)

    def generate(self, query: str, results: list[RetrievalResult]) -> str:
        """Generate an answer from retrieved chunks."""
        return self.llm.generate(query, results)

    def query(self, question: str, top_k: int | None = None) -> dict:
        """Full pipeline: hybrid retrieve → generate."""
        results = self.retrieve(question, top_k=top_k)

        if not results:
            return {
                "answer": "No relevant documents found.",
                "sources": [],
                "debug": {"retrieved_chunks": 0},
            }

        answer = self.generate(question, results)

        sources = [
            {
                "chunk_id": r.chunk.id,
                "source_file": r.chunk.metadata.get("source_file", "unknown"),
                "score": round(r.score, 4),
                "method": r.method,
                "preview": r.chunk.content[:100] + "...",
            }
            for r in results
        ]

        return {
            "answer": answer,
            "sources": sources,
            "debug": {
                "retrieved_chunks": len(results),
                "top_score": round(results[0].score, 4),
                "model": self.settings.llm_model,
                "retrieval_method": "hybrid",
            },
        }
