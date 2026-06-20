"""ChromaDB vector store for chunk storage and similarity search."""

import chromadb

from core.config import settings
from core.logging import get_logger
from core.models import Chunk, RetrievalResult
from core.retrieval.embeddings import EmbeddingModel

logger = get_logger(__name__)


class ChromaVectorStore:
    """Stores chunks in ChromaDB and retrieves by vector similarity."""

    def __init__(
        self,
        collection_name: str = "default",
        persist_dir: str | None = None,
        embedding_model: EmbeddingModel | None = None,
    ):
        self.embedding_model = embedding_model or EmbeddingModel()

        if persist_dir:
            self._client = chromadb.PersistentClient(path=persist_dir)
        else:
            self._client = chromadb.Client()

        self._collection = self._client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info(f"ChromaVectorStore: collection={collection_name}, count={self.count()}")

    def add_chunks(self, chunks: list[Chunk]) -> None:
        """Embed and store chunks."""
        if not chunks:
            return

        texts = [c.content for c in chunks]
        embeddings = self.embedding_model.embed(texts)

        self._collection.upsert(
            ids=[c.id for c in chunks],
            documents=texts,
            embeddings=embeddings,
            metadatas=[c.metadata for c in chunks],
        )
        logger.info(f"Added {len(chunks)} chunks to vector store")

    def search(
        self,
        query: str,
        top_k: int | None = None,
        where: dict | None = None,
    ) -> list[RetrievalResult]:
        """Search for chunks similar to the query."""
        top_k = top_k or settings.top_k
        query_embedding = self.embedding_model.embed_query(query)

        kwargs = {
            "query_embeddings": [query_embedding],
            "n_results": top_k,
            "include": ["documents", "metadatas", "distances"],
        }
        if where:
            kwargs["where"] = where

        results = self._collection.query(**kwargs)

        retrieval_results = []
        for doc_id, document, metadata, distance in zip(
            results["ids"][0],
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            # ChromaDB cosine distance = 1 - similarity, so convert back
            score = 1.0 - distance
            chunk = Chunk(
                id=doc_id,
                document_id=metadata.get("source_file", "").replace(".md", "").replace(".txt", ""),
                content=document,
                metadata=metadata,
            )
            retrieval_results.append(RetrievalResult(chunk=chunk, score=score, method="vector"))

        logger.info(
            f"Vector search: query='{query[:50]}...' "
            f"top_k={top_k}, results={len(retrieval_results)}, "
            f"top_score={retrieval_results[0].score:.3f}" if retrieval_results else
            f"Vector search: query='{query[:50]}...' top_k={top_k}, results=0"
        )
        return retrieval_results

    def count(self) -> int:
        return self._collection.count()

    def reset(self) -> None:
        """Delete all items from the collection."""
        self._client.delete_collection(self._collection.name)
        self._collection = self._client.get_or_create_collection(
            name=self._collection.name,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info("Vector store reset")
