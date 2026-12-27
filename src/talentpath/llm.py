"""LLM client wrapper + context-budgeting helpers.

Thin layer over the Anthropic API so every call is traced and cost-accounted in one
place. Swap the model via settings.model.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .config import settings

try:  # tiktoken is only used for budgeting; keep import soft for skeleton runs
    import tiktoken

    _enc = tiktoken.get_encoding("cl100k_base")
except Exception:  # pragma: no cover
    _enc = None


def count_tokens(text: str) -> int:
    """Approximate token count for budgeting (cl100k is close enough for planning)."""
    if _enc is None:
        return max(1, len(text) // 4)
    return len(_enc.encode(text))


def budget(chunks: list[str], ceiling: int | None = None) -> list[str]:
    """Trim an ordered (highest-priority-first) list of context chunks to a token ceiling.

    Context engineering lives here: higher-ranked graph facts / retrieved chunks survive
    when the window is tight.
    """
    ceiling = ceiling or settings.context_budget
    kept: list[str] = []
    used = 0
    for c in chunks:
        t = count_tokens(c)
        if used + t > ceiling:
            break
        kept.append(c)
        used += t
    return kept


@dataclass
class LLMResult:
    text: str
    input_tokens: int = 0
    output_tokens: int = 0
    model: str = ""

    @property
    def cost_usd(self) -> float:
        """Rough cost from token counts; wire real per-model prices here."""
        # TODO: pull live prices; placeholder rates per 1M tokens.
        rate_in, rate_out = 3.0, 15.0
        return (self.input_tokens * rate_in + self.output_tokens * rate_out) / 1_000_000


class LLM:
    """Anthropic client wrapper. Instantiated lazily so skeleton imports don't need a key."""

    def __init__(self, model: str | None = None, max_tokens: int | None = None):
        self.model = model or settings.model
        self.max_tokens = max_tokens or settings.max_tokens
        self._client = None

    def _ensure_client(self):
        if self._client is None:
            import anthropic  # local import keeps skeleton importable without the dep

            self._client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        return self._client

    def complete(self, system: str, user: str) -> LLMResult:
        """Single-shot completion. TODO: add streaming + tool-use loop variants."""
        client = self._ensure_client()
        msg = client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        usage = getattr(msg, "usage", None)
        return LLMResult(
            text=msg.content[0].text,
            input_tokens=getattr(usage, "input_tokens", 0),
            output_tokens=getattr(usage, "output_tokens", 0),
            model=self.model,
        )


class MockLLM:
    """Deterministic, offline stand-in for the LLM so the pipeline runs with no API key.

    Returns a fixed response; token counts are estimated so cost/latency plumbing still
    exercises. Swap to the real client by setting TALENTPATH_LLM=anthropic (+ an API key).
    """

    def __init__(self, model: str = "mock"):
        self.model = model

    def complete(self, system: str, user: str) -> LLMResult:
        return LLMResult(
            text="[mock-llm] deterministic offline response",
            input_tokens=count_tokens(system) + count_tokens(user),
            output_tokens=8,
            model=self.model,
        )


def get_llm():
    """Return the active LLM per settings: real Anthropic client only when explicitly
    enabled and a key is present; otherwise the deterministic MockLLM."""
    if settings.llm_mode == "anthropic" and settings.anthropic_api_key:
        return LLM()
    return MockLLM()
