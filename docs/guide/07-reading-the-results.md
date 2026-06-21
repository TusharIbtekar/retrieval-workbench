# Reading the Results

When you run `scripts/demo_no_key.py` (or any pipeline's `query(... )` with `--debug`), you get
ranked lists of chunks, each with a **score** and a **`[method]`** tag. The catch that trips
everyone up: **the score means something different in each tier, on a different scale.** This page
decodes the output using the exact numbers from a real run.

## The shape of one result line

```
1. [vector] payments.md  score=0.3247
   # Payments The payment system uses Stripe for credit card processing...
```

| Part | Meaning |
|------|---------|
| `1.` | Rank — 1 is the best match in this list |
| `[vector]` | **Method** — which stage produced or labelled this result (`vector`, `hybrid`, `rerank`, `compressed`) |
| `payments.md` | Source document the chunk came from |
| `score=0.3247` | Relevance score — **the scale depends on the method** (see below) |
| second line | A ~90-character preview of the chunk's text |

---

## Basic tier — vector similarity (0 to 1)

```
1. [vector] ecommerce-platform-spec.md  score=0.4952   ← "...Stripe as primary card provider..."
2. [vector] payments.md                 score=0.3247
5. [vector] data-pipeline-requirements.md score=0.2775
```

The basic tier scores by **cosine similarity** between the query embedding and each chunk
embedding. ChromaDB returns a *distance*; the code converts it back with `score = 1.0 - distance`
(`core/retrieval/vector_store.py`). So:

- Range is roughly **0.0 → 1.0**, higher = closer in *meaning*.
- Your top hit (0.4952) won because that chunk literally lists **Stripe** as the card provider —
  a strong meaning match for "Stripe PCI DSS".
- Rough intuition: `> 0.5` strong, `0.3–0.5` moderate, `< 0.3` weak/tangential.

These scores **are** comparable to each other within one vector search.

---

## Hybrid tier — RRF fused score (tiny on purpose)

```
1. [hybrid] ecommerce-platform-spec.md     score=0.0328
2. [hybrid] data-pipeline-requirements.md  score=0.0313
```

Hybrid runs vector search **and** BM25 keyword search, then merges them with **Reciprocal Rank
Fusion** (`core/retrieval/hybrid.py`). The formula sums, across both lists:

```
score(chunk) = Σ  1 / (60 + rank)
```

That's why the numbers look tiny — a single appearance contributes at most `1/(60+1) ≈ 0.0164`.
**The magnitude is meaningless on its own; only the ordering matters.**

**Worked example from your run:** the #1 chunk scored `0.0328 ≈ 2 × 0.0164`. That means it ranked
**#1 in both** vector *and* BM25 — both methods agreed it's the best, so RRF floated it to the top.
That's exactly what hybrid is designed to reward.

Also note the log line `BM25 search: ... results=2`: BM25 only matches **literal words**, and
"Stripe", "PCI", "DSS" are rare exact terms, so it found just 2 chunks — while vector search found
10 by meaning. Hybrid combines both strengths.

> ⚠️ Do **not** compare a hybrid `0.0328` to a basic `0.4952`. Different scales entirely.

---

## Advanced tier — a 3-stage funnel

The advanced tier prints three blocks because retrieval happens in stages. The chunk count
**shrinks** at each step: `20 → 5 → 4` in your run.

### Stage 1 — hybrid candidates (before rerank), 20 chunks
```
1) hybrid candidates (before rerank) (20 chunks):
   1. [hybrid] mobile-app-requirements.md  score=0.0164
   ...
```
Same hybrid + RRF as above, but deliberately **widened** to 20 candidates
(`rerank_fetch_k=20` in `config.yaml`) so the reranker has more to work with. Still RRF scores.
Notice the ordering here is rough — workout/mobile chunks rank high even for a *refunds* query,
because fast retrieval is only approximate.

### Stage 2 — after cross-encoder rerank, top 5
```
2) after cross-encoder rerank (5 chunks):
   1. [rerank] ecommerce-platform-spec.md  score=-9.1740
   2. [rerank] ecommerce-platform-spec.md  score=-10.0622
```
A cross-encoder reads the query and each chunk **together** and rescores them
(`core/reranking/cross_encoder.py`). Two things surprise people:

- **Scores are not 0–1.** They're raw model **logits** — unbounded, and **often negative**.
  Higher (less negative) = more relevant. `-9.17` outranks `-10.06`.
- **All your scores were very negative (~ -9 to -11).** That's the model honestly saying *"none of
  these chunks strongly answer 'how do refunds work?'"* — because **the sample docs contain no
  refund content**. This is signal, not a bug: uniformly very-negative top scores are a hint that
  **the answer probably isn't in your corpus.** The reranker still reorders them best-effort
  (it surfaced the checkout/payment chunks, the closest thing available).

### Stage 3 — after context compression, 4 chunks
```
3) after context compression (4 chunks):
   2. [compressed] ecommerce-platform-spec.md  score=-10.0622
      ### Payment Flow  1. User selects payment method 2. Payment confirmation or failure...
```
Compression (`core/generation/compression.py`) keeps only the **sentences** in each chunk that are
relevant to the query, and **drops a whole chunk if nothing clears the bar**. In your run it went
`5 → 4` (`Compressed 5 chunks → 4 kept (dropped 1)`). Two things to notice:

- The **count dropped** because one chunk had no sufficiently-relevant sentence.
- The **preview text changed** vs Stage 2 — each surviving chunk is trimmed down to its relevant
  sentences. The score is carried over from the rerank stage.

---

## The one rule: don't compare scores across tiers

| Tier / stage | Score type | Typical range | Higher means |
|--------------|-----------|---------------|--------------|
| Basic (`vector`) | cosine similarity | `0.0 – 1.0` | more similar in meaning |
| Hybrid (`hybrid`) | RRF fused | `~0.01 – 0.05` | both methods agree |
| Advanced stage 2 (`rerank`) | cross-encoder logit | unbounded, often negative | more relevant to *this* query |
| Advanced stage 3 (`compressed`) | (carried over from rerank) | same as rerank | — |

Each scale answers a different question. Compare scores **within** a list, never **across** tiers.

## A quick "is it working?" checklist

- **Basic:** is the top score above ~0.3, and from a topically relevant document?
- **Hybrid:** do chunks that match on *both* keywords and meaning rise to the top (≈ 2× the base
  `0.0164`)?
- **Advanced:** are the rerank scores reasonable? If they're **all** strongly negative, the corpus
  likely doesn't contain the answer — try a query the sample docs actually cover (e.g. payments,
  API gateway, notifications), not refunds.

---

## Appendix: log lines you can safely ignore

The demo prints framework logs around the results. None of these are errors:

- **`ChromaVectorStore: collection=basic_rag, count=63`** — how many chunks are *already* stored in
  the persistent collection. It can be **higher than the `Ingested 60`** line because the store
  persists across runs and re-ingest **upserts by chunk id**; stale chunks from an earlier run
  (e.g. a different `chunk_size`) can linger. To start clean, delete `.workbench/chroma/`.
- **`Embedded N texts (cache hits: N, misses: 0)`** — the embedding cache doing its job; identical
  text isn't re-embedded (`core/retrieval/cache.py`).
- **`Warning: ... unauthenticated requests to the HF Hub`**, **`Loading weights: 100%`**,
  **`position_ids | UNEXPECTED`** — normal `sentence-transformers`/`transformers` model-loading
  output on first load. Harmless.

## What You Just Learned

- Every result line is `rank · [method] · source · score · preview`.
- **Vector** scores are 0–1 cosine similarity; **hybrid** scores are tiny RRF values where only
  order matters; **rerank** scores are unbounded logits that are often negative.
- The advanced tier is a **funnel**: 20 candidates → rerank to 5 → compress (may drop more).
- **Never compare scores across tiers** — different scales.
- All-negative rerank scores are a useful signal that the answer isn't in your documents.
