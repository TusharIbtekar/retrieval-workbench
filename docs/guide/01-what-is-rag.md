# What is RAG?

**RAG** stands for **Retrieval-Augmented Generation**. Let's break that down into plain English.

## The Problem

Imagine you have an AI assistant (like Claude) and you want to ask it questions about *your* company's documents — project specs, design docs, meeting notes. The AI is smart, but it hasn't read your documents. It can only answer from its general training.

It's like asking a brilliant friend for advice about your house's plumbing. They know a lot about plumbing in general, but they've never seen *your* house's blueprints. Their advice might be good, but it won't be specific to your situation.

## The Solution: Give the AI Your Documents

RAG solves this by doing two things:

1. **Retrieval** — Find the most relevant pieces of your documents for the question being asked
2. **Generation** — Give those pieces to the AI along with the question, so it can write an answer based on *your actual content*

Think of it like this: instead of asking your friend a question from memory, you first flip through your blueprints, find the relevant pages, hand them to your friend, and *then* ask the question. Now they can give you a specific, accurate answer.

## The Three Stages

Every RAG system has three stages. This is the core idea you'll see throughout this guide:

```plantuml
@startuml
actor User
participant Retriever
participant Reranker
participant Generator as "LLM (Claude)"

User -> Retriever: Ask a question
note over Retriever
  Search document chunks
  for relevant pieces
end note
Retriever -> Retriever: Return top-k similar chunks

Retriever -> Reranker: Pass candidate chunks
note over Reranker
  Re-score each chunk by
  relevance to the question
end note
Reranker -> Reranker: Keep only the best matches

Reranker -> Generator: Pass top chunks + question
note over Generator
  Build prompt with
  question + relevant chunks
end note
Generator --> User: Answer based on your documents
@enduml
```

## Why Not Just Give the AI All Your Documents?

Good question! Two reasons:

1. **Too much text.** AI models have a limit on how much text they can read at once (called a "context window"). Your documents might be thousands of pages — way too much.

2. **Noise drowns out signal.** Even if you could fit everything, the AI would struggle to find the needle in the haystack. Giving it just the relevant pieces leads to better answers.

## Three Levels of RAG

This project includes three RAG pipelines, each more sophisticated than the last:

- **Basic RAG** — Uses vector search (meaning-based similarity) to find relevant text, then Claude generates an answer. Simple, effective, and a great starting point.
- **Hybrid RAG** — Combines keyword search with vector search for better retrieval. Catches results that either method alone would miss.
- **Advanced RAG** — Adds query rewriting, reranking, and context compression. The full toolkit for production-quality retrieval.

Each builds on the last, so you'll understand every piece by the end.

## What You Just Learned

- **RAG** = find relevant documents + give them to an AI to answer questions
- It's like handing a smart friend the right pages before asking them a question
- Every RAG system has three stages: **Retrieval → Reranking → Generation**
- We retrieve specific pieces (not everything) because AI works better with focused, relevant context

## Try It Yourself

Once you've installed the project (see the [main README](README.md)), try running the basic pipeline:

```bash
# Ingest the sample documents
python -m apps.basic_rag.ingest --docs data/sample_docs/

# Ask a question
python -m apps.basic_rag.query "What are the payment requirements?"
```

Or start the hybrid RAG API and use the interactive docs:

```bash
uvicorn apps.hybrid_rag.api:app --reload
# Open http://localhost:8000/docs in your browser
```

Explore the code behind each stage:

- Retrieval: [`core/retrieval/`](../../core/retrieval/) — vector search, BM25, hybrid fusion
- Generation: [`core/generation/`](../../core/generation/) — LLM prompt building and calling
- App pipelines: [`apps/`](../../apps/) — compose stages into runnable pipelines
- Configuration: [`core/config.py`](../../core/config.py) — all model names and settings

**Next up:** [Documents and Chunks](02-documents-and-chunks.md) — why we split documents into smaller pieces
