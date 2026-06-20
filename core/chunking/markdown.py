"""Markdown-aware chunker — splits on headings, preserves heading hierarchy."""

import re

from core.models import Chunk, Document


def make_markdown_chunker(chunk_size: int = 512, overlap: int = 50):
    """Create a markdown chunker that splits on ## headings and preserves hierarchy.

    Returns a callable: (Document) -> list[Chunk]
    """
    if overlap >= chunk_size:
        raise ValueError("Overlap must be smaller than chunk size")

    def chunk(document: Document) -> list[Chunk]:
        text = document.content
        if not text.strip():
            return []

        sections = _split_on_headings(text)
        chunks = []
        index = 0

        for section in sections:
            heading = section["heading"]
            parent_heading = section["parent_heading"]
            body = section["body"].strip()

            if not body:
                continue

            # If section fits in one chunk, keep it whole
            if len(body) <= chunk_size:
                pieces = [body]
            else:
                pieces = _split_long_section(body, chunk_size, overlap)

            for piece in pieces:
                if not piece.strip():
                    continue
                chunks.append(
                    Chunk(
                        id=f"{document.id}::chunk_{index}",
                        document_id=document.id,
                        content=piece,
                        metadata={
                            **document.metadata,
                            "chunk_index": index,
                            "chunker": "markdown",
                            "heading": heading,
                            "parent_heading": parent_heading,
                        },
                    )
                )
                index += 1

        return chunks

    return chunk


def _split_on_headings(text: str) -> list[dict]:
    """Split markdown text into sections based on headings."""
    # Match lines starting with # (any level)
    heading_pattern = re.compile(r"^(#{1,6})\s+(.+)$", re.MULTILINE)

    matches = list(heading_pattern.finditer(text))

    if not matches:
        return [{"heading": "", "parent_heading": "", "body": text}]

    sections = []
    # Track heading hierarchy for parent resolution
    heading_stack: list[tuple[int, str]] = []

    # Content before first heading
    if matches[0].start() > 0:
        preamble = text[: matches[0].start()]
        if preamble.strip():
            sections.append({"heading": "", "parent_heading": "", "body": preamble})

    for i, match in enumerate(matches):
        level = len(match.group(1))
        heading_text = match.group(2).strip()

        # Update heading stack — pop everything at same or deeper level
        while heading_stack and heading_stack[-1][0] >= level:
            heading_stack.pop()

        parent = heading_stack[-1][1] if heading_stack else ""
        heading_stack.append((level, heading_text))

        # Extract body (text between this heading and the next)
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[start:end]

        sections.append({
            "heading": heading_text,
            "parent_heading": parent,
            "body": body,
        })

    return sections


def _split_long_section(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Split a long section into smaller pieces, preferring paragraph boundaries."""
    paragraphs = text.split("\n\n")
    pieces = []
    current = ""

    for para in paragraphs:
        # If a single paragraph exceeds chunk_size, hard-split it
        if len(para) > chunk_size:
            if current.strip():
                pieces.append(current)
                current = ""
            step = chunk_size - overlap
            for i in range(0, len(para), step):
                pieces.append(para[i : i + chunk_size])
            continue

        if current and len(current) + len(para) + 2 > chunk_size:
            pieces.append(current)
            if overlap > 0:
                current = current[-overlap:] + "\n\n" + para
            else:
                current = para
        else:
            current = current + "\n\n" + para if current else para

    if current.strip():
        pieces.append(current)

    return pieces
