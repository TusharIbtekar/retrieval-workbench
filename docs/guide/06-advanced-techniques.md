# Advanced Techniques

Hybrid search gets you good results. But the gap between *good* and *great* retrieval is usually
in the steps **around** retrieval — fixing the question before you search, and cleaning up the
results before you answer. This page covers four techniques the advanced pipeline stacks together.

## The Advanced Pipeline at a Glance

```plantuml
@startuml
actor User
participant "Query\nRewriter" as Rewrite
participant "Multi-Query" as Multi
participant "Hybrid\nRetriever" as Hybrid
participant "Reranker\n(cross-encoder)" as Rerank
participant "Compressor" as Compress
participant "Claude" as LLM

User -> Rewrite: "how do refunds work??"
Rewrite -> Multi: "refund process steps"
Multi -> Hybrid: 3 query variants
Hybrid -> Rerank: ~20 fused candidates
Rerank -> Compress: top 5, reordered
Compress -> LLM: only the relevant sentences
LLM --> User: grounded answer
@enduml
```

Every stage is optional and independent — but together they noticeably lift answer quality.
The implementation lives in [`apps/advanced_rag/pipeline.py`](../../apps/advanced_rag/pipeline.py).

## 1. Query Rewriting

Real user questions are messy: *"how do refunds work??"*, *"the payment thing"*, half-sentences.
Documents are written in clean, formal language. That mismatch hurts retrieval.

**Query rewriting** uses the LLM to turn a raw question into a single, clear, keyword-rich search
query *before* anything is retrieved:

```
"how do refunds work??"  →  "refund process steps and policy"
```

It's a tiny, cheap LLM call that pays off by making every downstream search better. See
[`core/retrieval/query_transform.py`](../../core/retrieval/query_transform.py) (`QueryRewriter`).

## 2. Multi-Query

Even a clean query is just *one* way of phrasing things. The document you need might use different
words. **Multi-query** asks the LLM for several alternative phrasings, retrieves for each, and
fuses the results:

```
"refund process steps"
  ├─ "how to get money back for an order"
  ├─ "return and refund policy"
  └─ "issue a refund to a customer"
```

Each variant runs through hybrid search, and the result lists are merged with the same
**Reciprocal Rank Fusion** you met on the [hybrid search page](05-hybrid-search.md). A chunk that
shows up for several phrasings rises to the top. This mainly improves **recall** — it stops a
single awkward wording from hiding a relevant document. See `MultiQueryGenerator` in the same file.

## 3. Reranking

Retrieval is built for speed: it compares the query and each chunk *separately* (a "bi-encoder"),
which scales to millions of chunks but is only roughly accurate.

A **cross-encoder** reranker reads the query and a chunk **together** and scores how well that
specific chunk answers that specific query. It's far more accurate — and far too slow to run over
a whole corpus. So we only run it over the ~20 candidates retrieval already found, and keep the
best 5:

```
20 candidates (fast, approximate)  →  rerank  →  top 5 (slow, accurate)
```

This is the single biggest quality lever in the pipeline. The model
(`cross-encoder/ms-marco-MiniLM-L-12-v2`, set in [`core/config.py`](../../core/config.py)) runs
locally — no API cost. See [`core/reranking/cross_encoder.py`](../../core/reranking/cross_encoder.py).

## 4. Context Compression

The top chunks are relevant *as a whole*, but usually only a sentence or two in each one actually
answers the question. The rest is filler that wastes tokens and distracts the model.

**Context compression** scores each *sentence* against the question (by embedding similarity),
keeps only the relevant ones, and drops any chunk where nothing clears the bar:

```
Chunk: "Our office cat is named Whiskers. To reset your password, go to
        Settings and click Reset Password. The cafeteria serves lunch at noon."
              ↓ compress (query: "how do I reset my password?")
Kept:  "To reset your password, go to Settings and click Reset Password."
```

Smaller, cleaner context means cheaper calls and sharper answers. See
[`core/generation/compression.py`](../../core/generation/compression.py).

## Seeing It Work

Every `query()` returns a `debug` block with the intermediate results of all four stages —
the rewritten query, the variants, how many candidates were found, and how many survived
reranking and compression:

```bash
python -m apps.advanced_rag.query "how do refunds work?" --debug
```

## When Is This Worth It?

| Technique | Helps most when… | Cost |
|-----------|------------------|------|
| Query rewriting | Users ask messy/short questions | 1 small LLM call |
| Multi-query | Vocabulary mismatch between questions and docs | N retrievals + 1 LLM call |
| Reranking | You retrieve many candidates and need precision | Local compute, no API |
| Compression | Chunks are long and mostly filler | Local compute, no API |

Each stage adds latency, so turn on what your use case needs. For a small, clean corpus, hybrid
search alone may be enough; for messy questions over large document sets, the full stack shines.

## What You Just Learned

- **Query rewriting** cleans up the question before retrieval
- **Multi-query** retrieves for several phrasings and fuses them to boost recall
- **Reranking** uses a slow-but-accurate cross-encoder on a small candidate set to boost precision
- **Context compression** trims chunks down to the sentences that matter
- The advanced pipeline stacks all four — and exposes each step in its `debug` output

You've gone from *what is RAG?* all the way to a full advanced pipeline. Now go experiment — swap
models in `config.yaml`, tweak the knobs, and watch the `debug` output to see how each stage
changes the results.

**Next up:** [Reading the Results](07-reading-the-results.md) — once you run the pipeline, this
page decodes what the scores and `[method]` tags in the output actually mean.
