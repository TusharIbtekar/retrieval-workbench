"""Context compression — trim retrieved chunks down to the sentences that matter.

Retrieved chunks are relevant *as a whole*, but usually only part of each chunk actually
answers the question. Sending the rest wastes tokens and dilutes the prompt. This compressor
scores each sentence against the query (by embedding similarity) and keeps only the relevant
ones, dropping a chunk entirely if nothing in it clears the bar.
"""

import re

import numpy as np

from core.logging import get_logger
from core.models import Chunk, RetrievalResult
from core.retrieval.embeddings import EmbeddingModel

logger = get_logger(__name__)

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


def _split_sentences(text: str) -> list[str]:
    return [s.strip() for s in _SENTENCE_SPLIT.split(text.strip()) if s.strip()]


def _cosine(a: np.ndarray, b: np.ndarray) -> float:
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    return float(np.dot(a, b) / denom) if denom else 0.0


class ContextCompressor:
    """Extractive sentence-level compressor driven by query similarity."""

    def __init__(
        self,
        embedding_model: EmbeddingModel | None = None,
        sentence_threshold: float = 0.2,
        drop_chunk_threshold: float = 0.15,
    ):
        self.embedding_model = embedding_model or EmbeddingModel()
        self.sentence_threshold = sentence_threshold
        self.drop_chunk_threshold = drop_chunk_threshold

    def compress(
        self,
        question: str,
        results: list[RetrievalResult],
    ) -> list[RetrievalResult]:
        """Keep only query-relevant sentences; drop chunks with nothing relevant."""
        if not results:
            return []

        query_emb = np.asarray(self.embedding_model.embed_query(question))

        compressed: list[RetrievalResult] = []
        for r in results:
            sentences = _split_sentences(r.chunk.content)
            if not sentences:
                continue

            sent_embs = [np.asarray(e) for e in self.embedding_model.embed(sentences)]
            scored = [(s, _cosine(query_emb, e)) for s, e in zip(sentences, sent_embs)]
            best = max(score for _, score in scored)

            # Nothing in this chunk is relevant — drop it.
            if best < self.drop_chunk_threshold:
                continue

            kept = [s for s, score in scored if score >= self.sentence_threshold]
            # If the bar dropped everything but the chunk survives, keep its best sentence.
            if not kept:
                kept = [max(scored, key=lambda x: x[1])[0]]

            compressed_chunk = Chunk(
                id=r.chunk.id,
                document_id=r.chunk.document_id,
                content=" ".join(kept),
                metadata=r.chunk.metadata,
            )
            compressed.append(
                RetrievalResult(chunk=compressed_chunk, score=r.score, method="compressed")
            )

        logger.info(
            f"Compressed {len(results)} chunks → {len(compressed)} kept "
            f"(dropped {len(results) - len(compressed)})"
        )
        return compressed
