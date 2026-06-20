"""Application settings — all model names and paths in one place."""

from pathlib import Path

import yaml
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Config-driven settings. Override via environment variables or YAML."""

    # Model names — never hardcode these elsewhere
    embedding_model: str = "all-MiniLM-L6-v2"
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-12-v2"
    llm_model: str = "claude-sonnet-4-20250514"

    # Retrieval defaults
    chunk_size: int = 512
    chunk_overlap: int = 50
    top_k: int = 5

    # Advanced RAG knobs
    multi_query_count: int = 3
    rerank_fetch_k: int = 20
    compression_enabled: bool = True

    # Paths
    workbench_dir: Path = Path(".workbench")
    chroma_dir: Path = Path(".workbench/chroma")
    cache_dir: Path = Path(".workbench/cache/embeddings")
    data_dir: Path = Path("data/sample_docs")

    # Logging
    log_level: str = "INFO"

    # API
    anthropic_api_key: str = ""

    model_config = {"env_prefix": "RAG_", "env_file": ".env", "extra": "ignore"}

    @classmethod
    def from_yaml(cls, path: str | Path, **overrides) -> "Settings":
        """Load settings from a YAML config file, with optional overrides."""
        config_path = Path(path)
        if not config_path.exists():
            return cls(**overrides)

        with open(config_path) as f:
            data = yaml.safe_load(f) or {}

        # Flatten nested 'models' key if present
        if "models" in data:
            data.update(data.pop("models"))

        data.update(overrides)
        return cls(**data)


# Default singleton — importable as `from core.config import settings`
settings = Settings()
