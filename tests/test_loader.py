"""Tests for the document loader."""

from pathlib import Path

import pytest

from core.ingestion.loader import load_directory


SAMPLE_DOCS_DIR = Path("data/sample_docs")


def test_loads_all_sample_docs():
    docs = load_directory(SAMPLE_DOCS_DIR)
    assert len(docs) == 5


def test_extracts_titles():
    docs = load_directory(SAMPLE_DOCS_DIR)
    titles = {doc.title for doc in docs}
    assert "E-Commerce Platform Specification" in titles
    assert "Mobile Fitness Tracking App Requirements" in titles
    assert "API Gateway Technical Design" in titles
    assert "Notification Service Specification" in titles
    assert "Data Pipeline Requirements" in titles


def test_document_ids_are_filenames_without_extension():
    docs = load_directory(SAMPLE_DOCS_DIR)
    ids = {doc.id for doc in docs}
    assert "ecommerce-platform-spec" in ids
    assert "api-gateway-design" in ids


def test_metadata_contains_source_info():
    docs = load_directory(SAMPLE_DOCS_DIR)
    for doc in docs:
        assert "source_file" in doc.metadata
        assert "file_type" in doc.metadata
        assert doc.metadata["file_type"] == "md"
        assert "char_count" in doc.metadata
        assert doc.metadata["char_count"] > 0


def test_documents_have_content():
    docs = load_directory(SAMPLE_DOCS_DIR)
    for doc in docs:
        assert len(doc.content) > 500, f"{doc.id} content too short"


def test_nonexistent_directory_raises():
    with pytest.raises(FileNotFoundError):
        load_directory("/nonexistent/path")


def test_ignores_unsupported_file_types(tmp_path):
    (tmp_path / "doc.md").write_text("# Test\nContent here")
    (tmp_path / "image.png").write_bytes(b"\x89PNG")
    (tmp_path / "notes.txt").write_text("Plain text notes")

    docs = load_directory(tmp_path)
    assert len(docs) == 2
    extensions = {doc.metadata["source_file"].split(".")[-1] for doc in docs}
    assert extensions == {"md", "txt"}


def test_handles_document_without_heading(tmp_path):
    (tmp_path / "no-heading.md").write_text("Just some text without a heading.")

    docs = load_directory(tmp_path)
    assert len(docs) == 1
    assert docs[0].title == ""
