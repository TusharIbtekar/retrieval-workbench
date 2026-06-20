"""Basic RAG pipeline: vector retrieval → Claude generation."""

from core.chunking.recursive import make_recursive_chunker
from core.config import Settings
from core.generation.llm import ClaudeLLM
from core.ingestion.loader import load_directory
from core.logging import get_logger
from core.models import RetrievalResult
from core.retrieval.vector_store import ChromaVectorStore

logger = get_logger(__name__)


class BasicRAGPipeline:
    """Three-stage pipeline: ingest → retrieve → generate."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or Settings()
        self.store = ChromaVectorStore(
            collection_name="basic_rag",
            persist_dir=str(self.settings.chroma_dir),
        )
        self.llm = ClaudeLLM(model_name=self.settings.llm_model)
        self._chunker = make_recursive_chunker(
            chunk_size=self.settings.chunk_size,
            overlap=self.settings.chunk_overlap,
        )

    def ingest(self, docs_dir: str) -> int:
        """Load, chunk, and store documents. Returns number of chunks ingested."""
        documents = load_directory(docs_dir)
        chunks = []
        for doc in documents:
            chunks.extend(self._chunker(doc))

        self.store.add_chunks(chunks)
        logger.info(f"Ingested {len(documents)} docs → {len(chunks)} chunks")
        return len(chunks)

    def retrieve(self, query: str, top_k: int | None = None) -> list[RetrievalResult]:
        """Retrieve relevant chunks for a query."""
        top_k = top_k or self.settings.top_k
        results = self.store.search(query, top_k=top_k)
        logger.info(
            f"Retrieved {len(results)} chunks for: '{query[:80]}'"
        )
        return results

    def generate(self, query: str, results: list[RetrievalResult]) -> str:
        """Generate an answer from retrieved chunks."""
        return self.llm.generate(query, results)

    def query(self, question: str, top_k: int | None = None) -> dict:
        """Full pipeline: retrieve → generate. Returns answer, sources, and debug info."""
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
            },
        }
