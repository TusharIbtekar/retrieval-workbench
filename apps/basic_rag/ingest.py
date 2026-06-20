"""CLI: Ingest documents into the basic RAG pipeline."""

import argparse

from apps.basic_rag.pipeline import BasicRAGPipeline


def main():
    parser = argparse.ArgumentParser(description="Ingest documents for basic RAG")
    parser.add_argument("--docs", default="data/sample_docs", help="Directory of documents to ingest")
    args = parser.parse_args()

    pipeline = BasicRAGPipeline()
    count = pipeline.ingest(args.docs)
    print(f"\nDone! Ingested {count} chunks into the basic RAG vector store.")


if __name__ == "__main__":
    main()
