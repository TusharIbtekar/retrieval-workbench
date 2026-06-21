# Embeddings and Vectors

This is where the magic of modern search happens. Instead of matching keywords, we teach the computer to understand *meaning*.

## The Keyword Problem

Traditional search works by matching words. If you search for "payment processing," it finds documents containing those exact words. But what about documents that say "transaction handling" or "checkout flow"? They're about the same topic, but keyword search misses them.

It's like searching a library by scanning every page for an exact phrase. You'd miss books that discuss the same topic using different words.

## What Are Embeddings?

An **embedding** is a way to convert text into a list of numbers (called a **vector**) that captures its meaning.

Think of it like GPS coordinates for meaning. Just as GPS coordinates tell you where a place is on a map, embeddings tell you where a piece of text sits in "meaning space." Texts about similar topics end up near each other, even if they use completely different words.

```
"payment processing"     → [0.82, -0.15, 0.44, ...]  (384 numbers)
"transaction handling"   → [0.79, -0.12, 0.41, ...]  (nearby!)
"workout tracking"       → [-0.31, 0.67, -0.22, ...]  (far away)
```

"Payment processing" and "transaction handling" get similar numbers because they mean similar things. "Workout tracking" gets very different numbers because it's about a completely different topic.

## How Similarity Search Works

Once we have embeddings for all our chunks and for the user's question, finding relevant chunks is simple: find the chunks whose embeddings are closest to the question's embedding.

```plantuml
@startuml
actor User
participant "Embedding\nModel" as Model
database "Vector Store\n(ChromaDB)" as Store

User -> Model: "What are the payment requirements?"
Model -> Model: Convert to vector [0.82, -0.15, ...]
Model -> Store: Find nearest vectors
Store -> Store: Compare distances to all stored chunks
Store --> User: Return closest chunks\n(payment-related content)
@enduml
```

This is called **similarity search** or **nearest neighbor search**. The vector store (ChromaDB in our case) is optimized to do this comparison very quickly, even across thousands of chunks.

## The Embedding Model

We use a model called `all-MiniLM-L6-v2` to create embeddings. It:

- Produces 384-dimensional vectors (each text becomes a list of 384 numbers)
- Is only ~22MB — small enough to run locally on any machine
- Can use Apple Silicon GPU acceleration (MPS) automatically when available

The model name is configurable in [`core/config.py`](../../core/config.py) — you can swap in a different model without changing any code.

## The Embedding Cache

Computing embeddings takes time. If you ingest the same documents twice, there's no reason to recompute. The **embedding cache** saves computed embeddings to disk, keyed by the text content and model name.

- First time embedding "payment processing" with model X → compute and save to cache
- Second time → instant cache hit, no computation needed

This is especially useful during development when you're iterating on your pipeline. See [`core/retrieval/cache.py`](../../core/retrieval/cache.py).

## Vector Store

The **vector store** is where we keep all our chunk embeddings so we can search them later. It handles:

- **Storing** chunks and their embeddings
- **Searching** by finding the nearest embeddings to a query
- **Persisting** data to disk so you don't have to re-ingest every time

We use ChromaDB, which runs entirely in your process — no server to set up. See [`core/retrieval/vector_store.py`](../../core/retrieval/vector_store.py).

## Why This Beats Keyword Search

| Scenario | Keyword Search | Vector Search |
|----------|---------------|---------------|
| Search "payment processing" | Finds docs with "payment processing" | Finds docs about payments, transactions, checkout, billing |
| Search "how to stay fit" | Finds docs with "stay fit" | Finds docs about workouts, exercise, health tracking |
| Typo: "paymnet" | Finds nothing | Still finds payment-related docs (meaning is close enough) |

Vector search understands *what you mean*, not just *what you typed*.

## What You Just Learned

- **Embeddings** convert text into numbers that capture meaning
- **Similar meanings** produce **similar numbers** — so we can find related content even without keyword matches
- A **vector store** holds all our chunk embeddings and finds the closest ones to a query
- The **embedding cache** avoids redundant computation by saving results to disk
- Vector search beats keyword search because it matches on meaning, not exact words

**Next up:** [Putting It Together](04-putting-it-together.md) — the full pipeline from question to answer
