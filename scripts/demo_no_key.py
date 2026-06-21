"""No-key demo: run each tier's *local* retrieval, no Anthropic API key required.

What runs locally (and is exercised here):
  basic    → vector search
  hybrid   → vector + BM25 + Reciprocal Rank Fusion
  advanced → hybrid + cross-encoder rerank + context compression

What is SKIPPED (because it calls Claude and needs RAG_ANTHROPIC_API_KEY):
  - advanced query rewriting + multi-query expansion
  - answer generation in every tier

So this script shows you the retrieved/reranked/compressed *context* — the part that
determines answer quality — without ever talking to Anthropic.

Usage:
    python scripts/demo_no_key.py "What are the payment requirements?"
    python scripts/demo_no_key.py --tier hybrid "Stripe PCI DSS"
    python scripts/demo_no_key.py --tier all --top-k 3 "how do refunds work?"
"""

import argparse

from apps.advanced_rag.pipeline import AdvancedRAGPipeline
from apps.basic_rag.pipeline import BasicRAGPipeline
from apps.hybrid_rag.pipeline import HybridRAGPipeline
from core.models import RetrievalResult

DEFAULT_QUESTION = "What are the payment requirements?"


def _print_results(label: str, results: list[RetrievalResult]) -> None:
    print(f"\n  {label} ({len(results)} chunks):")
    if not results:
        print("    (none)")
        return
    for i, r in enumerate(results, 1):
        source = r.chunk.metadata.get("source_file", "unknown")
        preview = r.chunk.content[:90].replace("\n", " ")
        print(f"    {i}. [{r.method}] {source}  score={r.score:.4f}")
        print(f"       {preview}...")


def _header(title: str) -> None:
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


def demo_basic(question: str, top_k: int, docs: str) -> None:
    _header("BASIC RAG  —  vector search only")
    pipeline = BasicRAGPipeline()
    pipeline.ingest(docs)
    results = pipeline.retrieve(question, top_k=top_k)
    _print_results("vector results", results)


def demo_hybrid(question: str, top_k: int, docs: str) -> None:
    _header("HYBRID RAG  —  vector + BM25 + RRF")
    pipeline = HybridRAGPipeline()
    pipeline.ingest(docs)
    results = pipeline.retrieve(question, top_k=top_k)
    _print_results("fused (RRF) results", results)


def demo_advanced(question: str, top_k: int, docs: str) -> None:
    _header("ADVANCED RAG  —  hybrid + rerank + compress  (LLM stages skipped)")
    pipeline = AdvancedRAGPipeline()
    pipeline.ingest(docs)

    # Skip rewrite/multi-query (they need the API key); search with the raw question.
    print("\n  NOTE: query rewriting + multi-query are skipped (they call Claude).")
    candidates = pipeline._retrieve_candidates([question])
    _print_results("1) hybrid candidates (before rerank)", candidates)

    reranked = pipeline.reranker.rerank(question, candidates, top_k=top_k)
    _print_results("2) after cross-encoder rerank", reranked)

    compressed = pipeline.compressor.compress(question, reranked)
    _print_results("3) after context compression", compressed)


TIERS = {"basic": demo_basic, "hybrid": demo_hybrid, "advanced": demo_advanced}


def main() -> None:
    parser = argparse.ArgumentParser(description="No-key local retrieval demo for each RAG tier")
    parser.add_argument("question", nargs="?", default=DEFAULT_QUESTION, help="The query to test")
    parser.add_argument(
        "--tier",
        choices=[*TIERS, "all"],
        default="all",
        help="Which tier to run (default: all)",
    )
    parser.add_argument("--top-k", type=int, default=5, help="Number of chunks to keep")
    parser.add_argument("--docs", default="data/sample_docs", help="Docs directory to ingest")
    args = parser.parse_args()

    print(f'\nQuery: "{args.question}"   (tier={args.tier}, top_k={args.top_k})')

    tiers = TIERS if args.tier == "all" else {args.tier: TIERS[args.tier]}
    for fn in tiers.values():
        fn(args.question, args.top_k, args.docs)

    print("\n" + "=" * 70)
    print("Done. No Anthropic API key was used.")
    print("=" * 70)


if __name__ == "__main__":
    main()
