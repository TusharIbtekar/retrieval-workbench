# Retrieval Workbench

A **progressive RAG starter**: learn Retrieval-Augmented Generation by building it up one technique
at a time — from a basic vector search to a full advanced pipeline with query rewriting, reranking,
and context compression. Every stage is explicit, logged, and inspectable.

> New to RAG? Start with the plain-English [**Beginner's Guide**](docs/guide/README.md) — no ML
> background required.

## The three tiers

The project is organized as three apps that share a common `core/`. Each tier adds techniques on
top of the previous one:

| Tier | Pipeline | What it adds |
|------|----------|--------------|
| **Basic** (`apps/basic_rag`) | vector search → Claude | Embeddings + similarity search |
| **Hybrid** (`apps/hybrid_rag`) | BM25 + vector + RRF → Claude | Keyword search fused with meaning |
| **Advanced** (`apps/advanced_rag`) | query rewrite + multi-query → hybrid → rerank → compress → Claude | Query transforms, cross-encoder reranking, context compression |

Every pipeline exposes the same surface — `ingest()`, `retrieve()`, `generate()`, and a
`query()` that returns `{answer, sources, debug}` with all intermediate results.

## Project structure

```
core/                 — shared building blocks
  ingestion/          — document loading
  chunking/           — text splitting (fixed, recursive, markdown-aware)
  retrieval/          — embeddings, Chroma vector store, BM25, hybrid (RRF),
                        query transforms, embedding cache
  reranking/          — cross-encoder reranker
  generation/         — Claude LLM wrapper, context compression
  config.py           — all settings & model names in one place
apps/
  basic_rag/          — vector search
  hybrid_rag/         — BM25 + vector + RRF
  advanced_rag/       — full advanced pipeline
scripts/
  demo_no_key.py      — try retrieval for every tier WITHOUT an API key
data/sample_docs/     — sample project-spec documents to index
docs/guide/           — beginner-friendly RAG guide (01–07)
tests/                — pytest suite (one file per module)
```

## Quickstart

**Requirements:** Python 3.14+, and (for answer generation) an Anthropic API key.

```bash
# 1. Install — pick the extras you need
python -m venv .venv && source .venv/bin/activate
pip install -e ".[basic,hybrid,advanced,dev]"

# 2. Set your API key (only needed to generate answers — see "No API key?" below)
cp .env.example .env
# edit .env and set RAG_ANTHROPIC_API_KEY=sk-ant-...
```

## Try it without an API key

Retrieval, reranking, and compression all run **locally** — only the LLM stages (query
rewriting/multi-query and answer generation) call Claude. The demo script exercises the local
stack for every tier, so you can see retrieval quality with **no key**:

```bash
# all tiers
python scripts/demo_no_key.py "What are the payment requirements?"

# one tier at a time
python scripts/demo_no_key.py --tier basic    "Stripe PCI DSS"
python scripts/demo_no_key.py --tier hybrid   "Stripe PCI DSS"
python scripts/demo_no_key.py --tier advanced "how does the API gateway work?"
```

Not sure what the scores and `[method]` tags mean? See
[**Reading the Results**](docs/guide/07-reading-the-results.md).

## Running the full pipelines

These generate answers and therefore need `RAG_ANTHROPIC_API_KEY`.

### Basic RAG
```bash
python -m apps.basic_rag.ingest --docs data/sample_docs/
python -m apps.basic_rag.query "What are the payment requirements?"
```

### Hybrid RAG
```bash
python -m apps.hybrid_rag.ingest --docs data/sample_docs/
uvicorn apps.hybrid_rag.api:app --reload          # then POST /ingest, /query
```

### Advanced RAG
```bash
python -m apps.advanced_rag.query "What are the payment requirements?" --debug
uvicorn apps.advanced_rag.api:app --reload
```

The FastAPI apps serve `/health`, `/ingest`, and `/query` (interactive docs at `/docs`).

## Configuration

- **Global defaults & model names:** [`core/config.py`](core/config.py) — a `Settings` object.
  Never hardcode model names elsewhere.
- **Environment overrides:** any setting via a `RAG_`-prefixed env var (e.g.
  `RAG_TOP_K=8`, `RAG_LLM_MODEL=...`), or a `.env` file.
- **Per-app overrides:** `apps/<app>/config.yaml` (loaded via `Settings.from_yaml()`).

Local artifacts (the Chroma DB and embedding cache) live under `.workbench/` and persist between
runs. Delete `.workbench/chroma/` to start indexing from a clean slate.

## Testing

```bash
pytest                       # full suite
pytest tests/test_hybrid.py  # a single module
pytest -v                    # verbose
```

The suite runs **without an API key** — the LLM calls are mocked, so retrieval, reranking, and
compression are all tested for real.

## Learn the concepts

The [`docs/guide/`](docs/guide/README.md) walks through everything in plain English:

1. [What is RAG?](docs/guide/01-what-is-rag.md)
2. [Documents and Chunks](docs/guide/02-documents-and-chunks.md)
3. [Embeddings and Vectors](docs/guide/03-embeddings-and-vectors.md)
4. [Putting It Together](docs/guide/04-putting-it-together.md)
5. [Hybrid Search](docs/guide/05-hybrid-search.md)
6. [Advanced Techniques](docs/guide/06-advanced-techniques.md)
7. [Reading the Results](docs/guide/07-reading-the-results.md)

## Tech stack

- **Embeddings & reranking:** [sentence-transformers](https://www.sbert.net/)
  (`all-MiniLM-L6-v2`, `cross-encoder/ms-marco-MiniLM-L-12-v2`)
- **Vector store:** [ChromaDB](https://www.trychroma.com/)
- **Keyword search:** [rank-bm25](https://github.com/dorianbrown/rank_bm25)
- **Generation:** [Claude](https://www.anthropic.com/) via the `anthropic` SDK (model configurable)
- **API:** [FastAPI](https://fastapi.tiangolo.com/) + Uvicorn
- **Config:** Pydantic Settings
