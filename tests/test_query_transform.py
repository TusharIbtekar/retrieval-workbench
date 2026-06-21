"""Tests for query rewriting and multi-query expansion (LLM mocked)."""

from unittest.mock import MagicMock

from core.retrieval.query_transform import MultiQueryGenerator, QueryRewriter, _clean_line


def test_clean_line_strips_numbering_and_bullets():
    assert _clean_line("1. how to reset password") == "how to reset password"
    assert _clean_line("- reset password") == "reset password"
    assert _clean_line('"reset password"') == "reset password"


def test_rewrite_returns_cleaned_single_line():
    llm = MagicMock()
    llm.complete.return_value = '"payment refund process steps"\n'
    rewriter = QueryRewriter(llm=llm)

    assert rewriter.rewrite("how do refunds work??") == "payment refund process steps"
    llm.complete.assert_called_once()


def test_rewrite_falls_back_to_original_when_empty():
    llm = MagicMock()
    llm.complete.return_value = "   "
    assert QueryRewriter(llm=llm).rewrite("original question") == "original question"


def test_multi_query_returns_n_distinct_variants():
    llm = MagicMock()
    llm.complete.return_value = (
        "1. refund process\n"
        "2. how to get money back\n"
        "3. return an order\n"
        "3. return an order\n"  # duplicate should be dropped
    )
    variants = MultiQueryGenerator(llm=llm).expand("refunds", n=3)

    assert variants == ["refund process", "how to get money back", "return an order"]


def test_multi_query_falls_back_to_question():
    llm = MagicMock()
    llm.complete.return_value = ""
    assert MultiQueryGenerator(llm=llm).expand("only question") == ["only question"]
