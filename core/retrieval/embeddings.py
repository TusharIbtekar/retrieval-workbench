"""Embedding model wrapper with cache integration and MPS auto-detection."""

import torch
from sentence_transformers import SentenceTransformer

from core.config import settings
from core.logging import get_logger
from core.retrieval.cache import EmbeddingCache

logger = get_logger(__name__)


def _detect_device() -> str:
    if torch.backends.mps.is_available():
        return "mps"
    if torch.cuda.is_available():
        return "cuda"
    return "cpu"


class EmbeddingModel:
    """Wraps sentence-transformers with caching and device auto-detection."""

    def __init__(
        self,
        model_name: str | None = None,
        cache: EmbeddingCache | None = None,
        device: str | None = None,
    ):
        self.model_name = model_name or settings.embedding_model
        self.device = device or _detect_device()
        self.cache = cache or EmbeddingCache(settings.cache_dir)
        self._model: SentenceTransformer | None = None
        logger.info(f"EmbeddingModel: {self.model_name} on {self.device}")

    @property
    def model(self) -> SentenceTransformer:
        if self._model is None:
            self._model = SentenceTransformer(self.model_name, device=self.device)
        return self._model

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Embed a list of texts, using cache where possible."""
        cached = self.cache.get_batch(texts, self.model_name)

        uncached_indices = [i for i in range(len(texts)) if i not in cached]
        uncached_texts = [texts[i] for i in uncached_indices]

        if uncached_texts:
            raw = self.model.encode(uncached_texts, show_progress_bar=False)
            new_embeddings = [emb.tolist() for emb in raw]
            self.cache.set_batch(uncached_texts, self.model_name, new_embeddings)

            for idx, emb in zip(uncached_indices, new_embeddings):
                cached[idx] = emb

        stats = self.cache.stats()
        logger.info(
            f"Embedded {len(texts)} texts "
            f"(cache hits: {len(texts) - len(uncached_texts)}, misses: {len(uncached_texts)})"
        )

        return [cached[i] for i in range(len(texts))]

    def embed_query(self, text: str) -> list[float]:
        """Embed a single query string."""
        return self.embed([text])[0]
