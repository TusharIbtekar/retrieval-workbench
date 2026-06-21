# Documents and Chunks

Before we can search over our documents, we need to prepare them. This page explains what documents and chunks are, and why splitting documents into smaller pieces is essential for good retrieval.

## What's a Document?

In this project, a **document** is simply a text file — a project spec, a design doc, a requirements file. Each document has:

- **An ID** — usually the filename (e.g., `api-gateway-design`)
- **A title** — extracted from the first `#` heading
- **Content** — the full text
- **Metadata** — information about the file: its name, type, character count

You can see the Document model in [`core/models.py`](../../core/models.py) and the loader in [`core/ingestion/loader.py`](../../core/ingestion/loader.py).

## Why Split Documents?

Imagine you have a 10-page project spec and someone asks: "What are the payment requirements?" The answer is probably in one or two paragraphs, not spread across all 10 pages.

If we give the AI the entire document, two things go wrong:

1. **The AI gets distracted.** It has to sift through pages of irrelevant content to find the answer. More noise means worse answers.
2. **We can't rank relevance.** We want to say "this paragraph is 95% relevant" — but if the whole document is one blob, we can only say "this document is somewhat relevant."

The solution: split documents into smaller pieces called **chunks**.

## What's a Chunk?

A **chunk** is a piece of a document, typically a few hundred characters long. Each chunk:

- Has its own ID (e.g., `api-gateway-design::chunk_3`)
- Knows which document it came from
- Carries metadata from its parent document
- Is small enough to be meaningful but large enough to be useful

Think of it like a book index. Instead of saying "the answer is somewhere in Chapter 5," we can say "the answer is on page 47, second paragraph."

## Chunking Strategies

There are several ways to split a document into chunks. This project implements four:

### Fixed-Size Chunking

The simplest approach: split the text every N characters.

```
Document: "The quick brown fox jumps over the lazy dog and runs away fast"

Chunk size: 20 characters
├── "The quick brown fox "
├── "jumps over the lazy "
└── "dog and runs away fa"   ← Oops! "fast" got cut in half
```

Simple, but it can split sentences or even words awkwardly.

### Fixed-Size with Overlap

Same as above, but each chunk overlaps with the next by some characters. This way, if a sentence gets split, both chunks still contain the full context.

```
Chunk size: 20, Overlap: 5
├── "The quick brown fox "
├── " fox jumps over the "    ← "fox" appears in both chunks
├── " the lazy dog and ru"
└── "nd runs away fast"
```

**Why overlap matters:** Imagine a key sentence sits right at the boundary between two chunks. Without overlap, it gets split and neither chunk has the complete thought. With overlap, at least one chunk captures it fully.

Think of it like reading a book with a bookmark. You don't start the next reading session exactly where you left off — you re-read the last paragraph to remember the context. That's what overlap does.

### Recursive Chunking

The smartest approach: split on natural boundaries in the text, trying the largest boundaries first:

1. First, try splitting on double newlines (`\n\n`) — these usually separate paragraphs or sections
2. If chunks are still too big, split on single newlines (`\n`)
3. Still too big? Split on sentences (`. `)
4. Last resort: split on words

This preserves the document's natural structure as much as possible.

```plantuml
@startuml
start
:Take a section of text;

if (Fits in chunk size?) then (yes)
  :Keep as one chunk;
  stop
else (no)
  if (Has paragraph breaks \\n\\n?) then (yes)
    :Split on paragraph breaks;
  elseif (Has line breaks \\n?) then (yes)
    :Split on line breaks;
  elseif (Has sentences?) then (yes)
    :Split on sentence boundaries;
  else (no)
    :Split on word boundaries;
  endif
  :Recursively check each piece;
  stop
endif
@enduml
```

### Markdown Chunking

Since our documents are markdown files, we can do even better than recursive chunking — split on **headings**. The markdown chunker:

1. Splits the document at each `##` heading
2. Tracks the **heading hierarchy** — so a chunk under "### JWT Tokens" knows its parent is "## Authentication"
3. Falls back to paragraph splitting if a section is still too long

This means each chunk comes with rich metadata: not just "which file," but "which section and subsection."

```
# API Gateway
## Authentication         ← chunk boundary
### JWT Tokens            ← chunk with parent="Authentication"
### API Keys              ← chunk with parent="Authentication"
## Rate Limiting          ← chunk boundary
### Strategy              ← chunk with parent="Rate Limiting"
```

This metadata enables **filtering** — you can search only within a specific document or section. For example, "find chunks about tokens, but only from the API gateway spec." See [`core/chunking/markdown.py`](../../core/chunking/markdown.py) and [`core/retrieval/filters.py`](../../core/retrieval/filters.py).

## The Chunk Model

Each chunk carries enough information to trace it back to its source:

```python
class Chunk(BaseModel):
    id: str           # "api-gateway-design::chunk_3"
    document_id: str  # "api-gateway-design"
    content: str      # The actual text
    metadata: dict    # Source file, heading, position, etc.
```

See the full model in [`core/models.py`](../../core/models.py) and the chunking implementations in [`core/chunking/`](../../core/chunking/).

## What You Just Learned

- **Documents** are your source files — specs, docs, notes
- **Chunks** are smaller pieces of documents, optimized for retrieval
- We chunk because smaller pieces give us better relevance ranking and less noise
- **Overlap** prevents important context from being lost at chunk boundaries
- **Recursive chunking** respects natural text structure (paragraphs, sentences) instead of cutting blindly
- **Markdown chunking** uses headings as boundaries and tracks section hierarchy for metadata filtering

**Next up:** [Embeddings and Vectors](03-embeddings-and-vectors.md) — how computers understand the *meaning* of text
