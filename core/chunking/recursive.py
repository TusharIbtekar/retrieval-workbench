"""Recursive chunker — splits on natural text boundaries."""

from core.models import Chunk, Document

# Separators tried in order: paragraph → line → sentence → word
SEPARATORS = ["\n\n", "\n", ". ", " "]


def make_recursive_chunker(chunk_size: int = 512, overlap: int = 50):
    """Create a recursive chunker function.

    Returns a callable: (Document) -> list[Chunk]
    """
    if overlap >= chunk_size:
        raise ValueError("Overlap must be smaller than chunk size")

    def chunk(document: Document) -> list[Chunk]:
        text = document.content
        if not text.strip():
            return []

        raw_chunks = _split_recursive(text, SEPARATORS, chunk_size)
        merged = _merge_with_overlap(raw_chunks, chunk_size, overlap)

        chunks = []
        for index, chunk_text in enumerate(merged):
            if chunk_text.strip():
                chunks.append(
                    Chunk(
                        id=f"{document.id}::chunk_{index}",
                        document_id=document.id,
                        content=chunk_text,
                        metadata={
                            **document.metadata,
                            "chunk_index": index,
                            "chunker": "recursive",
                        },
                    )
                )
        return chunks

    return chunk


def _split_recursive(text: str, separators: list[str], chunk_size: int) -> list[str]:
    """Split text using the first separator that works, recurse on pieces still too big."""
    if len(text) <= chunk_size:
        return [text]

    if not separators:
        return [text[i : i + chunk_size] for i in range(0, len(text), chunk_size)]

    sep = separators[0]
    remaining_seps = separators[1:]

    pieces = _split_keeping_separator(text, sep)

    if len(pieces) == 1:
        return _split_recursive(text, remaining_seps, chunk_size)

    result = []
    for piece in pieces:
        if len(piece) <= chunk_size:
            result.append(piece)
        else:
            result.extend(_split_recursive(piece, remaining_seps, chunk_size))

    return result


def _split_keeping_separator(text: str, separator: str) -> list[str]:
    """Split text but keep the separator attached to the beginning of each piece (except the first)."""
    parts = text.split(separator)
    if len(parts) == 1:
        return parts

    result = [parts[0]]
    for part in parts[1:]:
        result.append(separator + part)
    return [p for p in result if p]


def _merge_with_overlap(pieces: list[str], chunk_size: int, overlap: int) -> list[str]:
    """Merge small pieces together and add overlap between chunks."""
    if not pieces:
        return []

    # First pass: merge small adjacent pieces
    merged = []
    current = pieces[0]

    for piece in pieces[1:]:
        if len(current) + len(piece) <= chunk_size:
            current += piece
        else:
            merged.append(current)
            current = piece

    merged.append(current)

    if overlap == 0 or len(merged) <= 1:
        return merged

    # Second pass: add overlap from end of previous chunk to start of next
    result = [merged[0]]
    for i in range(1, len(merged)):
        prev = merged[i - 1]
        overlap_text = prev[-overlap:] if len(prev) >= overlap else prev
        result.append(overlap_text + merged[i])

    return result
