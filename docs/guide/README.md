# Retrieval Workbench — Beginner's Guide

Welcome! This guide explains how RAG (Retrieval-Augmented Generation) works, in plain English. No prior AI or machine learning knowledge required.

## Reading Order

Work through these pages in order — each one builds on the last:

1. **[What is RAG?](01-what-is-rag.md)** — The big picture: why we need RAG and how it works at a high level
2. **[Documents and Chunks](02-documents-and-chunks.md)** — Why we split documents into pieces and how chunking works
3. **[Embeddings and Vectors](03-embeddings-and-vectors.md)** — How computers understand meaning and find similar text
4. **[Putting It Together](04-putting-it-together.md)** — The full basic pipeline: from question to answer
5. **[Hybrid Search](05-hybrid-search.md)** — Combining keyword and meaning-based search
6. **[Advanced Techniques](06-advanced-techniques.md)** — Query rewriting, reranking, and compression
7. **[Reading the Results](07-reading-the-results.md)** — What the scores and `[method]` tags in the output actually mean

## Before You Start

You'll need:
- Python 3.14+
- An Anthropic API key (for the generation step)

```bash
# Clone and install
git clone <repo-url>
cd retrieval-workbench
python -m venv .venv && source .venv/bin/activate
pip install -e ".[basic,hybrid,advanced,dev]"

# Set your API key
cp .env.example .env
# Edit .env and add your RAG_ANTHROPIC_API_KEY
```
