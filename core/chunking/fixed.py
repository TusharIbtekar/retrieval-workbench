"""Fixed-size chunker with configurable overlap."""

from core.models import Chunk, Document


def make_fixed_chunker(chunk_size: int = 512, overlap: int = 50):
    """Create a fixed-size chunker function.

    Returns a callable: (Document) -> list[Chunk]
    """
    if overlap >= chunk_size:
        raise ValueError("Overlap must be smaller than chunk size")

    def chunk(document: Document) -> list[Chunk]:
        text = document.content
        if not text.strip():
            return []

        chunks = []
        start = 0
        index = 0
        step = chunk_size - overlap

        while start < len(text):
            end = start + chunk_size
            chunk_text = text[start:end]

            if chunk_text.strip():
                chunks.append(
                    Chunk(
                        id=f"{document.id}::chunk_{index}",
                        document_id=document.id,
                        content=chunk_text,
                        metadata={
                            **document.metadata,
                            "chunk_index": index,
                            "chunk_start": start,
                            "chunk_end": min(end, len(text)),
                            "chunker": "fixed",
                        },
                    )
                )
                index += 1

            start += step

        return chunks

    return chunk
