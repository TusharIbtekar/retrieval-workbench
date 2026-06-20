"""Load documents from a directory of .md/.txt files."""

import re
from pathlib import Path

from core.logging import get_logger
from core.models import Document

logger = get_logger(__name__)

SUPPORTED_EXTENSIONS = {".md", ".txt"}


def load_directory(directory: str | Path) -> list[Document]:
    """Load all .md and .txt files from a directory into Document objects."""
    directory = Path(directory)
    if not directory.exists():
        raise FileNotFoundError(f"Directory not found: {directory}")

    documents = []
    for path in sorted(directory.iterdir()):
        if path.suffix not in SUPPORTED_EXTENSIONS:
            continue
        if path.name.startswith("."):
            continue

        content = path.read_text(encoding="utf-8")
        title = _extract_title(content)

        doc = Document(
            id=path.stem,
            title=title,
            content=content,
            metadata={
                "source_file": path.name,
                "file_type": path.suffix.lstrip("."),
                "char_count": len(content),
            },
        )
        documents.append(doc)

    logger.info(f"Loaded {len(documents)} documents from {directory}")
    return documents


def _extract_title(content: str) -> str:
    """Extract title from the first # heading, if present."""
    match = re.match(r"^#\s+(.+)$", content, re.MULTILINE)
    return match.group(1).strip() if match else ""
