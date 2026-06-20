# Retrieval Workbench

Progressive RAG starter: basic → hybrid → advanced retrieval techniques.

## Project Structure

```
core/               — shared modules (config, models, retrieval, generation)
  ingestion/        — document loading
  chunking/         — text splitting strategies
  retrieval/        — embeddings, vector store, BM25, hybrid search, cache
  reranking/        — cross-encoder reranking
  generation/       — LLM wrapper, context compression
apps/
  basic_rag/        — vector search → Claude
  hybrid_rag/       — BM25 + vector + RRF → Claude
  advanced_rag/     — query rewrite + multi-query + rerank + compress → Claude
data/sample_docs/   — sample project spec documents
docs/guide/         — beginner-friendly RAG guide
tests/              — pytest tests
```

## How to Run

```bash
# Install all extras
pip install -e ".[basic,hybrid,dev]"

# Run tests
pytest

# Basic RAG
python -m apps.basic_rag.ingest --docs data/sample_docs/
python -m apps.basic_rag.query "What are the payment requirements?"

# Hybrid RAG
python -m apps.hybrid_rag.ingest --docs data/sample_docs/
uvicorn apps.hybrid_rag.api:app --reload

# Advanced RAG (query rewrite + multi-query + rerank + compress)
python -m apps.advanced_rag.query "What are the payment requirements?" --debug
uvicorn apps.advanced_rag.api:app --reload
```

## Conventions

- **All model names** come from `core/config.py` Settings or per-app YAML — never hardcoded.
- **Pipeline stages** are explicit: retriever → reranker → generator. Never mix stages.
- **Every query()** returns `{answer, sources, debug}` with intermediate results.
- **Logging**: use `from core.logging import get_logger` — log inputs/outputs at each pipeline stage.
- **Tests**: each module has its own test file in `tests/`.
- **After each step**: review and update `docs/guide/` pages to reflect current state.

## Config

- Global: `core/config.py` (Settings with env var overrides, prefix `RAG_`)
- Per-app: `apps/<app>/config.yaml` (loaded via `Settings.from_yaml()`)
- Secrets: `.env` file (gitignored), see `.env.example`

## Testing

```bash
pytest                          # all tests
pytest tests/test_loader.py     # specific test
pytest -v                       # verbose
```
