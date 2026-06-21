"""Advanced RAG pipeline: rewrite → multi-query → hybrid retrieve → RRF → rerank → compress → Claude.

Each stage is explicit and logged. `query()` returns the canonical {answer, sources, debug},
with debug exposing every intermediate so the pipeline can be inspected end to end.
"""

from pathlib import Path

from core.chunking.recursive import make_recursive_chunker
from core.config import Settings
from core.generation.compression import ContextCompressor
from core.generation.llm import ClaudeLLM
from core.ingestion.loader import load_directory
from core.logging import get_logger
from core.models import Chunk, RetrievalResult
from core.reranking.cross_encoder import CrossEncoderReranker
from core.retrieval.bm25 import BM25Retriever
from core.retrieval.embeddings import EmbeddingModel
from core.retrieval.hybrid import HybridRetriever, reciprocal_rank_fusion
from core.retrieval.query_transform import MultiQueryGenerator, QueryRewriter
from core.retrieval.vector_store import ChromaVectorStore

logger = get_logger(__name__)

CONFIG_PATH = Path(__file__).parent / "config.yaml"


class AdvancedRAGPipeline:
    """Five-stage retrieval pipeline plus generation."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or Settings.from_yaml(CONFIG_PATH)

        # One embedding model shared by the vector store and the compressor.
        self.embedding_model = EmbeddingModel(model_name=self.settings.embedding_model)
        self.vector_store = ChromaVectorStore(
            collection_name="advanced_rag",
            persist_dir=str(self.settings.chroma_dir),
            embedding_model=self.embedding_model,
        )
        self.bm25 = BM25Retriever()
        self.hybrid = HybridRetriever(vector_store=self.vector_store, bm25=self.bm25)

        self.llm = ClaudeLLM(model_name=self.settings.llm_model)
        self.rewriter = QueryRewriter(llm=self.llm)
        self.multi_query = MultiQueryGenerator(llm=self.llm)
        self.reranker = CrossEncoderReranker(model_name=self.settings.reranker_model)
        self.compressor = ContextCompressor(embedding_model=self.embedding_model)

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

    def _expand_queries(self, question: str) -> tuple[str, list[str]]:
        """Rewrite the question, then fan it out into distinct query variants."""
        rewritten = self.rewriter.rewrite(question)
        variants = self.multi_query.expand(rewritten, n=self.settings.multi_query_count)

        queries = [rewritten]
        for v in variants:
            if v.lower() not in {q.lower() for q in queries}:
                queries.append(v)
        return rewritten, queries

    def _retrieve_candidates(self, queries: list[str]) -> list[RetrievalResult]:
        """Hybrid-retrieve for each query and fuse the lists with RRF."""
        fetch_k = self.settings.rerank_fetch_k
        result_lists = [self.hybrid.search(q, top_k=fetch_k) for q in queries]
        fused = reciprocal_rank_fusion(result_lists)
        logger.info(f"Fused {len(queries)} query result lists → {len(fused)} candidates")
        return fused[:fetch_k]

    def retrieve(self, query: str, top_k: int | None = None) -> list[RetrievalResult]:
        """Full retrieval: rewrite → multi-query → hybrid → RRF → rerank."""
        top_k = top_k or self.settings.top_k
        _, queries = self._expand_queries(query)
        candidates = self._retrieve_candidates(queries)
        return self.reranker.rerank(query, candidates, top_k=top_k)

    def generate(self, query: str, results: list[RetrievalResult]) -> str:
        return self.llm.generate(query, results)

    def query(self, question: str, top_k: int | None = None) -> dict:
        """Full pipeline with all advanced stages; returns answer, sources, and rich debug."""
        top_k = top_k or self.settings.top_k

        rewritten, queries = self._expand_queries(question)
        candidates = self._retrieve_candidates(queries)

        if not candidates:
            return {
                "answer": "No relevant documents found.",
                "sources": [],
                "debug": {
                    "rewritten_query": rewritten,
                    "query_variants": queries,
                    "candidates_before_rerank": 0,
                },
            }

        reranked = self.reranker.rerank(question, candidates, top_k=top_k)

        if self.settings.compression_enabled:
            compressed = self.compressor.compress(question, reranked)
            final = compressed or reranked  # never send an empty context
        else:
            compressed = reranked
            final = reranked

        answer = self.generate(question, final)

        # Scores are keyed by chunk id so compression dropping a chunk can't misalign them.
        fused_scores = {c.chunk.id: c.score for c in candidates}
        rerank_scores = {rr.chunk.id: rr.score for rr in reranked}
        sources = [
            {
                "chunk_id": r.chunk.id,
                "source_file": r.chunk.metadata.get("source_file", "unknown"),
                "score": round(fused_scores.get(r.chunk.id, r.score), 4),
                "rerank_score": round(rerank_scores.get(r.chunk.id, r.score), 4),
                "preview": r.chunk.content[:100] + "...",
            }
            for r in final
        ]

        return {
            "answer": answer,
            "sources": sources,
            "debug": {
                "rewritten_query": rewritten,
                "query_variants": queries,
                "candidates_before_rerank": len(candidates),
                "reranked": len(reranked),
                "compressed_chunks": len(final),
                "compression_enabled": self.settings.compression_enabled,
                "top_rerank_score": round(reranked[0].score, 4),
                "model": self.settings.llm_model,
                "retrieval_method": "advanced",
            },
        }
