"""CLI: Ingest documents into the hybrid RAG pipeline (vector + BM25)."""

import argparse

from apps.hybrid_rag.pipeline import HybridRAGPipeline


def main():
    parser = argparse.ArgumentParser(description="Ingest documents for hybrid RAG")
    parser.add_argument("--docs", default="data/sample_docs", help="Directory of documents to ingest")
    args = parser.parse_args()

    pipeline = HybridRAGPipeline()
    count = pipeline.ingest(args.docs)
    print(f"\nDone! Ingested {count} chunks into the hybrid RAG vector + BM25 indexes.")


if __name__ == "__main__":
    main()
