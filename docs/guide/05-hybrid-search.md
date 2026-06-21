# Hybrid Search

Vector search is powerful, but it's not perfect. Sometimes the best results come from combining it with good old keyword search. That's what hybrid search does.

## The Weakness of Vector Search Alone

Vector search finds text with similar *meaning*. But sometimes you want an exact match:

- Searching for "PCI DSS" — you want documents that literally mention this compliance standard
- Searching for "BM25 algorithm" — you want the exact term, not just vaguely related content
- Searching for error code "ERR_429" — meaning-based search won't help here

Vector search might return documents about "security compliance" or "search algorithms" instead — related in meaning, but not what you need.

## The Weakness of Keyword Search Alone

Keyword search (BM25) finds documents containing your exact words. But it misses synonyms and related concepts:

- Searching for "payment processing" won't find documents about "transaction handling"
- Searching for "fitness tracking" won't find documents about "workout monitoring"
- Misspellings break keyword search entirely

## Best of Both Worlds

Hybrid search runs *both* methods and combines the results:

```plantuml
@startuml
actor User
participant "Hybrid\nRetriever" as Hybrid
participant "Vector\nSearch" as Vector
participant "BM25\nKeyword Search" as BM25

User -> Hybrid: "PCI DSS payment requirements"

Hybrid -> Vector: Search by meaning
Vector --> Hybrid: Results ranked by similarity

Hybrid -> BM25: Search by keywords
BM25 --> Hybrid: Results ranked by keyword match

Hybrid -> Hybrid: Reciprocal Rank Fusion\n(combine both rankings)
Hybrid --> User: Fused results\n(best of both methods)
@enduml
```

A document about "PCI DSS compliance for credit card transactions" would:
- Score well in **BM25** because it contains "PCI DSS"
- Score well in **vector search** because it's about payment requirements
- Score **highest in hybrid** because both methods agree it's relevant

## How Fusion Works: Reciprocal Rank Fusion (RRF)

When we have two ranked lists, we need a way to merge them. We use **Reciprocal Rank Fusion** — a simple but effective formula:

```
score(document) = sum of 1/(k + rank) across all lists
```

Where `k` is a constant (we use 60) and `rank` is the document's position in each list.

**Example:** A document ranked #1 in vector search and #3 in BM25:
- Vector contribution: 1/(60 + 1) = 0.0164
- BM25 contribution: 1/(60 + 3) = 0.0159
- Total RRF score: 0.0323

A document that appears in *both* lists always scores higher than one that appears in only one list. This naturally boosts results that both methods agree on.

## BM25: How Keyword Search Works

BM25 (Best Matching 25) is the standard algorithm behind keyword search. It scores documents by:

1. **Term frequency** — words that appear more often in a chunk score higher
2. **Inverse document frequency** — rare words (like "PCI") count more than common words (like "the")
3. **Document length normalization** — longer chunks don't automatically score higher

It's fast, simple, and surprisingly effective for exact-match queries. See the implementation in [`core/retrieval/bm25.py`](../../core/retrieval/bm25.py).

## When to Use Which

| Query Type | Best Method | Why |
|-----------|-------------|-----|
| Conceptual: "how does authentication work?" | Vector | Meaning matters more than exact words |
| Exact term: "JWT RS256 token" | BM25 | You want documents with those specific terms |
| Mixed: "rate limiting strategy for API" | Hybrid | Benefits from both meaning and keyword matching |

In practice, **hybrid search is almost always the best default** because you rarely know in advance which type of query your users will ask.

## What You Just Learned

- **Vector search** is great at meaning but can miss exact terms
- **BM25 keyword search** is great at exact matches but misses synonyms
- **Hybrid search** combines both using Reciprocal Rank Fusion
- Documents that both methods agree on get the highest scores
- Hybrid is the best default for real-world use cases

**Next up:** [Advanced Techniques](06-advanced-techniques.md) — query rewriting, reranking, and context compression
