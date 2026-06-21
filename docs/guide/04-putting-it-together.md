# Putting It Together

Now you know the building blocks — documents, chunks, embeddings, and vector search. Let's see how they all connect into a working RAG pipeline.

## The Full Journey of a Question

When you ask the basic RAG pipeline a question, here's everything that happens:

```plantuml
@startuml
actor User
participant "Pipeline" as Pipeline
participant "Vector Store\n(ChromaDB)" as Store
participant "Embedding\nModel" as Embed
participant "Claude\n(LLM)" as LLM

User -> Pipeline: "What are the payment requirements?"
Pipeline -> Embed: Embed the question
Embed --> Pipeline: Question vector [0.82, -0.15, ...]
Pipeline -> Store: Find nearest chunk vectors
Store --> Pipeline: Top 5 matching chunks

Pipeline -> Pipeline: Build prompt:\n"Context: [chunks]\nQuestion: ..."
Pipeline -> LLM: Send prompt
LLM --> Pipeline: Generated answer

Pipeline --> User: Answer + sources + debug info
@enduml
```

## Before You Can Ask: Ingestion

Before the pipeline can answer questions, it needs to process your documents. This is called **ingestion** — it happens once (or whenever your documents change):

```plantuml
@startuml
participant "Document\nLoader" as Loader
participant "Chunker" as Chunker
participant "Embedding\nModel" as Embed
participant "Cache" as Cache
database "Vector Store\n(ChromaDB)" as Store

Loader -> Loader: Read .md/.txt files\nfrom directory
Loader -> Chunker: Pass documents
Chunker -> Chunker: Split into chunks\n(~512 chars each)
Chunker -> Embed: Pass chunk texts

Embed -> Cache: Check for cached embeddings
Cache --> Embed: Return cached (if any)
Embed -> Embed: Compute new embeddings\nfor uncached chunks
Embed -> Cache: Save new embeddings

Embed -> Store: Store chunks + embeddings
@enduml
```

You run ingestion from the command line:

```bash
python -m apps.basic_rag.ingest --docs data/sample_docs/
```

This loads the 5 sample documents, splits them into chunks, embeds each chunk, and stores everything in ChromaDB.

## The Three Stages in Code

The basic RAG pipeline has three clearly separated methods. Each does one thing:

### 1. Retrieve

```python
results = pipeline.retrieve("What are the payment requirements?")
# Returns: list of RetrievalResult (chunk + relevance score)
```

This embeds your question, searches the vector store, and returns the most similar chunks ranked by score.

### 2. Generate

```python
answer = pipeline.generate(question, results)
# Returns: string answer from Claude
```

This takes your question and the retrieved chunks, builds a prompt, and sends it to Claude. The prompt tells Claude to answer based *only* on the provided context.

### 3. Query (combines both)

```python
result = pipeline.query("What are the payment requirements?")
# Returns: {answer, sources, debug}
```

This is the full pipeline — retrieve then generate. It also returns **sources** (which chunks were used) and **debug** info (scores, model used, etc.).

## What the Output Looks Like

When you run a query:

```bash
python -m apps.basic_rag.query "What are the payment requirements?"
```

You get:

- **Answer** — Claude's response based on the retrieved context
- **Sources** — which documents and chunks contributed to the answer, with relevance scores
- **Debug** (optional) — internal details like chunk count and top score

The sources let you verify the answer against the original documents — you always know *where* the information came from.

## The Prompt

The prompt sent to Claude looks like this:

```
System: You are a helpful assistant that answers questions based on the
provided context. Use ONLY the context below to answer.

User:
Context:
[Source 1: ecommerce-platform-spec.md]
The platform must integrate with multiple payment providers...

[Source 2: ecommerce-platform-spec.md]
All payment processing must be PCI DSS Level 1 compliant...

---

Question: What are the payment requirements?

Answer based on the context above.
```

The key instruction is **"use ONLY the context"** — this prevents the AI from making things up. If the answer isn't in the retrieved chunks, it says so.

## What You Just Learned

- The basic RAG pipeline has two phases: **ingestion** (once) and **querying** (as many times as you want)
- Ingestion: load documents → chunk → embed → store in vector database
- Querying: embed question → find similar chunks → build prompt → generate answer
- The pipeline always returns **sources** so you can verify where the answer came from
- The prompt constrains the AI to answer only from the provided context

**Next up:** [Hybrid Search](05-hybrid-search.md) — why combining keyword search with vector search gives even better results
