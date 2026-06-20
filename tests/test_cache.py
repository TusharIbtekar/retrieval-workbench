"""Tests for the embedding cache."""

from core.retrieval.cache import EmbeddingCache


def test_set_and_get(tmp_path):
    cache = EmbeddingCache(cache_dir=tmp_path)
    embedding = [0.1, 0.2, 0.3]
    cache.set("hello world", "test-model", embedding)
    result = cache.get("hello world", "test-model")
    assert result == embedding


def test_cache_miss_returns_none(tmp_path):
    cache = EmbeddingCache(cache_dir=tmp_path)
    assert cache.get("not cached", "test-model") is None


def test_different_models_different_keys(tmp_path):
    cache = EmbeddingCache(cache_dir=tmp_path)
    cache.set("same text", "model-a", [1.0, 2.0])
    cache.set("same text", "model-b", [3.0, 4.0])
    assert cache.get("same text", "model-a") == [1.0, 2.0]
    assert cache.get("same text", "model-b") == [3.0, 4.0]


def test_batch_operations(tmp_path):
    cache = EmbeddingCache(cache_dir=tmp_path)
    texts = ["hello", "world", "foo"]
    embeddings = [[0.1], [0.2], [0.3]]
    cache.set_batch(texts, "test-model", embeddings)

    cached = cache.get_batch(texts, "test-model")
    assert len(cached) == 3
    assert cached[0] == [0.1]
    assert cached[2] == [0.3]


def test_partial_batch_hit(tmp_path):
    cache = EmbeddingCache(cache_dir=tmp_path)
    cache.set("hello", "test-model", [0.1])

    cached = cache.get_batch(["hello", "world"], "test-model")
    assert 0 in cached
    assert 1 not in cached


def test_stats_tracking(tmp_path):
    cache = EmbeddingCache(cache_dir=tmp_path)
    cache.set("hello", "m", [0.1])
    cache.get("hello", "m")  # hit
    cache.get("miss", "m")  # miss
    stats = cache.stats()
    assert stats["hits"] == 1
    assert stats["misses"] == 1
