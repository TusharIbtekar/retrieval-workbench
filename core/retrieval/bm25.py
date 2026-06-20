"""BM25 keyword-based retriever."""

import re

from rank_bm25 import BM25Okapi

from core.logging import get_logger
from core.models import Chunk, RetrievalResult

logger = get_logger(__name__)


def _tokenize(text: str) -> list[str]:
    """Simple whitespace + punctuation tokenizer."""
    return re.findall(r"\w+", text.lower())


class BM25Retriever:
    """Keyword-based retrieval using BM25 scoring."""

    def __init__(self):
        self._chunks: list[Chunk] = []
        self._bm25: BM25Okapi | None = None

    def add_chunks(self, chunks: list[Chunk]) -> None:
        self._chunks.extend(chunks)
        corpus = [_tokenize(c.content) for c in self._chunks]
        self._bm25 = BM25Okapi(corpus)
        logger.info(f"BM25 index built with {len(self._chunks)} chunks")

    def search(self, query: str, top_k: int = 5) -> list[RetrievalResult]:
        if not self._bm25 or not self._chunks:
            return []

        tokens = _tokenize(query)
        scores = self._bm25.get_scores(tokens)

        ranked = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)[:top_k]

        results = [
            RetrievalResult(chunk=self._chunks[idx], score=float(score), method="bm25")
            for idx, score in ranked
            if score > 0
        ]

        logger.info(
            f"BM25 search: query='{query[:50]}', "
            f"results={len(results)}, "
            f"top_score={results[0].score:.3f}" if results else
            f"BM25 search: query='{query[:50]}', results=0"
        )
        return results

    def count(self) -> int:
        return len(self._chunks)

    def reset(self) -> None:
        self._chunks = []
        self._bm25 = None
