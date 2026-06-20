"""Hybrid retriever — combines vector and BM25 results using Reciprocal Rank Fusion."""

from core.logging import get_logger
from core.models import RetrievalResult
from core.retrieval.bm25 import BM25Retriever
from core.retrieval.vector_store import ChromaVectorStore

logger = get_logger(__name__)


def reciprocal_rank_fusion(
    result_lists: list[list[RetrievalResult]],
    k: int = 60,
) -> list[RetrievalResult]:
    """Fuse multiple ranked lists using RRF: score(d) = sum(1 / (k + rank_i(d)))."""
    scores: dict[str, float] = {}
    chunk_map: dict[str, RetrievalResult] = {}

    for results in result_lists:
        for rank, r in enumerate(results):
            chunk_id = r.chunk.id
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank + 1)
            # Keep the result with the highest individual score
            if chunk_id not in chunk_map or r.score > chunk_map[chunk_id].score:
                chunk_map[chunk_id] = r

    fused = sorted(scores.items(), key=lambda x: x[1], reverse=True)

    return [
        RetrievalResult(
            chunk=chunk_map[chunk_id].chunk,
            score=fused_score,
            method="hybrid",
        )
        for chunk_id, fused_score in fused
    ]


class HybridRetriever:
    """Combines vector search and BM25 search via Reciprocal Rank Fusion."""

    def __init__(
        self,
        vector_store: ChromaVectorStore,
        bm25: BM25Retriever,
        rrf_k: int = 60,
    ):
        self.vector_store = vector_store
        self.bm25 = bm25
        self.rrf_k = rrf_k

    def search(self, query: str, top_k: int = 5) -> list[RetrievalResult]:
        # Retrieve from both sources with extra candidates for better fusion
        fetch_k = top_k * 2

        vector_results = self.vector_store.search(query, top_k=fetch_k)
        bm25_results = self.bm25.search(query, top_k=fetch_k)

        logger.info(
            f"Hybrid search: vector={len(vector_results)} results, "
            f"bm25={len(bm25_results)} results"
        )

        fused = reciprocal_rank_fusion([vector_results, bm25_results], k=self.rrf_k)

        logger.info(
            f"RRF fusion: {len(fused)} unique chunks, returning top {top_k}"
        )
        return fused[:top_k]
