"""CLI: Query the basic RAG pipeline."""

import argparse
import json

from apps.basic_rag.pipeline import BasicRAGPipeline


def main():
    parser = argparse.ArgumentParser(description="Query the basic RAG pipeline")
    parser.add_argument("question", help="The question to ask")
    parser.add_argument("--top-k", type=int, default=5, help="Number of chunks to retrieve")
    parser.add_argument("--debug", action="store_true", help="Print debug info")
    args = parser.parse_args()

    pipeline = BasicRAGPipeline()
    result = pipeline.query(args.question, top_k=args.top_k)

    print(f"\nAnswer:\n{result['answer']}\n")
    print("Sources:")
    for s in result["sources"]:
        print(f"  - {s['source_file']} (score: {s['score']}) — {s['preview'][:60]}...")

    if args.debug:
        print(f"\nDebug:\n{json.dumps(result['debug'], indent=2)}")


if __name__ == "__main__":
    main()
