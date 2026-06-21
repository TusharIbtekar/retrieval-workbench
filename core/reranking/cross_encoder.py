"""Cross-encoder reranker — rescores retrieved candidates with a query-aware model.

A bi-encoder (the embedding model) scores query and chunk independently; a cross-encoder
reads the (query, chunk) pair together and is far more accurate, but too slow to run over a
whole corpus. So it runs only over the handful of candidates a cheap retriever already found.
"""

from sentence_transformers import CrossEncoder

from core.config import settings
from core.logging import get_logger
from core.models import RetrievalResult
from core.retrieval.embeddings import _detect_device

logger = get_logger(__name__)


class CrossEncoderReranker:
    """Reranks RetrievalResults by cross-encoder relevance to the query."""

    def __init__(self, model_name: str | None = None, device: str | None = None):
        self.model_name = model_name or settings.reranker_model
        self.device = device or _detect_device()
        self._model: CrossEncoder | None = None
        logger.info(f"CrossEncoderReranker: {self.model_name} on {self.device}")

    @property
    def model(self) -> CrossEncoder:
        if self._model is None:
            self._model = CrossEncoder(self.model_name, device=self.device)
        return self._model

    def rerank(
        self,
        query: str,
        results: list[RetrievalResult],
        top_k: int | None = None,
    ) -> list[RetrievalResult]:
        """Rescore results against the query and return the top_k, highest first."""
        if not results:
            return []

        pairs = [[query, r.chunk.content] for r in results]
        scores = self.model.predict(pairs, show_progress_bar=False)

        reranked = [
            RetrievalResult(chunk=r.chunk, score=float(score), method="rerank")
            for r, score in zip(results, scores)
        ]
        reranked.sort(key=lambda r: r.score, reverse=True)

        top_k = top_k or settings.top_k
        logger.info(
            f"Reranked {len(results)} candidates → top {top_k} "
            f"(top_score={reranked[0].score:.3f})"
        )
        return reranked[:top_k]
