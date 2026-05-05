"""LLM reviewer — independent call that produces a patched Document.

Providers:
- 'none' (stub): noop reviewer that returns CANNOT_REPAIR. Used for unit tests
  and CI (zero cost).
- 'claude-subagent': dispatches to Claude via the Task tool (natural context
  isolation). Only used in real runs. Current implementation is a stub
  pending phase-09 continuation — real integration requires subagent wiring.

The claude-api provider was removed per validated decision 2026-04-09.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

ReviewerStatus = Literal["REPAIRED", "CANNOT_REPAIR"]


@dataclass
class ReviewerRequest:
    document: dict[str, Any]
    issues: list[dict[str, str]]
    schema_excerpt: str


@dataclass
class ReviewerResponse:
    status: ReviewerStatus
    patched_document: dict[str, Any] | None
    explanation: str


class StubReviewer:
    """No-op reviewer — returns CANNOT_REPAIR. Used for unit tests and CI."""

    def review(self, req: ReviewerRequest) -> ReviewerResponse:
        return ReviewerResponse(
            status="CANNOT_REPAIR",
            patched_document=None,
            explanation=(
                "Stub reviewer (reviewer_provider='none'): no actual repair "
                "performed. Use reviewer_provider='claude-subagent' for real "
                "repairs."
            ),
        )


class ClaudeSubagentReviewer:
    """Real reviewer using Claude Task tool subagent.

    Current state: STUB IMPLEMENTATION. The actual subagent integration
    lives in phase-09 continuation — this class exists to validate the
    interface contract but always returns CANNOT_REPAIR for now.

    When integrated: spawn a Task with the repair prompt and parse the
    returned JSON as patched_document.
    """

    def __init__(self, model: str = "claude-sonnet-4") -> None:
        self.model = model

    def review(self, req: ReviewerRequest) -> ReviewerResponse:
        # Phase-09 continuation will replace this with a real Task call.
        return ReviewerResponse(
            status="CANNOT_REPAIR",
            patched_document=None,
            explanation=(
                f"ClaudeSubagentReviewer({self.model}) not yet integrated. "
                f"Phase-09 continuation will wire this to the Task tool."
            ),
        )


def make_reviewer(provider: str, model: str = "claude-sonnet-4"):
    """Factory: map provider name to reviewer instance."""
    if provider == "none":
        return StubReviewer()
    if provider == "claude-subagent":
        return ClaudeSubagentReviewer(model=model)
    raise ValueError(
        f"Unknown reviewer_provider: {provider!r}. "
        f"Allowed: 'none' | 'claude-subagent' (claude-api removed 2026-04-09)"
    )
