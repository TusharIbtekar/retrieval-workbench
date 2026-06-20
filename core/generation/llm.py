"""Claude LLM wrapper for RAG generation."""

import anthropic

from core.config import settings
from core.logging import get_logger
from core.models import RetrievalResult

logger = get_logger(__name__)

SYSTEM_PROMPT = """You are a helpful assistant that answers questions based on the provided context.
Use ONLY the context below to answer. If the context doesn't contain enough information, say so.
Be specific and cite which document the information comes from when possible."""

USER_PROMPT_TEMPLATE = """Context:
{context}

Question: {question}

Answer based on the context above."""


def build_context(results: list[RetrievalResult]) -> str:
    """Format retrieval results into a context string for the LLM."""
    parts = []
    for i, r in enumerate(results, 1):
        source = r.chunk.metadata.get("source_file", "unknown")
        parts.append(f"[Source {i}: {source}]\n{r.chunk.content}")
    return "\n\n---\n\n".join(parts)


class ClaudeLLM:
    """Calls Claude API with retrieved context to generate answers."""

    def __init__(self, model_name: str | None = None, api_key: str | None = None):
        self.model_name = model_name or settings.llm_model
        self._client = anthropic.Anthropic(api_key=api_key or settings.anthropic_api_key or None)

    def complete(self, prompt: str, system: str | None = None, max_tokens: int = 256) -> str:
        """General-purpose single-turn completion (used by query transforms, etc.)."""
        message = self._client.messages.create(
            model=self.model_name,
            max_tokens=max_tokens,
            system=system or "You are a helpful assistant.",
            messages=[{"role": "user", "content": prompt}],
        )
        return message.content[0].text

    def generate(self, question: str, results: list[RetrievalResult]) -> str:
        """Generate an answer given a question and retrieval results."""
        context = build_context(results)

        logger.info(
            f"Generating answer: model={self.model_name}, "
            f"context_chunks={len(results)}, context_chars={len(context)}"
        )

        message = self._client.messages.create(
            model=self.model_name,
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            messages=[
                {"role": "user", "content": USER_PROMPT_TEMPLATE.format(context=context, question=question)},
            ],
        )

        answer = message.content[0].text
        logger.info(f"Generated answer: {len(answer)} chars, stop_reason={message.stop_reason}")
        return answer
