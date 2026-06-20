"""Disk-based embedding cache to avoid re-embedding unchanged content."""

import hashlib
import json
from pathlib import Path

from core.logging import get_logger

logger = get_logger(__name__)


class EmbeddingCache:
    """Caches embeddings keyed by hash(model_name + text). Stored as JSON in .workbench/cache/embeddings/."""

    def __init__(self, cache_dir: str | Path = ".workbench/cache/embeddings"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._hits = 0
        self._misses = 0

    def _key(self, text: str, model_name: str) -> str:
        return hashlib.sha256((model_name + text).encode()).hexdigest()

    def _path(self, key: str) -> Path:
        return self.cache_dir / f"{key}.json"

    def get(self, text: str, model_name: str) -> list[float] | None:
        path = self._path(self._key(text, model_name))
        if path.exists():
            self._hits += 1
            return json.loads(path.read_text())
        self._misses += 1
        return None

    def set(self, text: str, model_name: str, embedding: list[float]) -> None:
        path = self._path(self._key(text, model_name))
        path.write_text(json.dumps(embedding))

    def get_batch(self, texts: list[str], model_name: str) -> dict[int, list[float]]:
        """Return {index: embedding} for texts that are cached."""
        results = {}
        for i, text in enumerate(texts):
            cached = self.get(text, model_name)
            if cached is not None:
                results[i] = cached
        return results

    def set_batch(self, texts: list[str], model_name: str, embeddings: list[list[float]]) -> None:
        for text, embedding in zip(texts, embeddings):
            self.set(text, model_name, embedding)

    def stats(self) -> dict:
        return {"hits": self._hits, "misses": self._misses}
