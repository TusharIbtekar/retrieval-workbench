"""Query-side transforms — improve recall before retrieval runs.

A raw user question is often a poor search query: under-specified, conversational, or phrased
differently from the documents. Two cheap LLM passes help:

- **Rewrite**: turn the question into one clean, keyword-rich query.
- **Multi-query**: generate several alternative phrasings so a single awkward wording doesn't
  sink recall. Each variant is retrieved separately and the result lists are fused (RRF).

These live under `retrieval/` because they are retrieval preprocessing, even though they call
the LLM via the shared `ClaudeLLM` wrapper.
"""

import re

from core.generation.llm import ClaudeLLM
from core.logging import get_logger

logger = get_logger(__name__)

_LIST_PREFIX = re.compile(r"^\s*(?:\d+[.)]|[-*•])\s*")

REWRITE_SYSTEM = (
    "You rewrite a user's question into a single, clear, keyword-rich search query. "
    "Output ONLY the rewritten query on one line — no preamble, quotes, or explanation."
)

MULTI_QUERY_SYSTEM = (
    "You generate alternative phrasings of a search query to improve document retrieval. "
    "Output ONE query per line, no numbering, no preamble — just the queries."
)


def _clean_line(line: str) -> str:
    return _LIST_PREFIX.sub("", line).strip().strip('"').strip()


class QueryRewriter:
    """Rewrites a raw question into a cleaner retrieval query."""

    def __init__(self, llm: ClaudeLLM | None = None):
        self.llm = llm or ClaudeLLM()

    def rewrite(self, question: str) -> str:
        raw = self.llm.complete(question, system=REWRITE_SYSTEM, max_tokens=128)
        rewritten = _clean_line(raw.splitlines()[0]) if raw.strip() else ""
        result = rewritten or question
        logger.info(f"Rewrote query: '{question[:50]}' → '{result[:50]}'")
        return result


class MultiQueryGenerator:
    """Generates N alternative phrasings of a query."""

    def __init__(self, llm: ClaudeLLM | None = None):
        self.llm = llm or ClaudeLLM()

    def expand(self, question: str, n: int = 3) -> list[str]:
        prompt = f"Generate {n} alternative search queries for: {question}"
        raw = self.llm.complete(prompt, system=MULTI_QUERY_SYSTEM, max_tokens=256)

        variants: list[str] = []
        for line in raw.splitlines():
            cleaned = _clean_line(line)
            if cleaned and cleaned.lower() not in {v.lower() for v in variants}:
                variants.append(cleaned)

        variants = variants[:n] or [question]
        logger.info(f"Expanded into {len(variants)} query variants")
        return variants
