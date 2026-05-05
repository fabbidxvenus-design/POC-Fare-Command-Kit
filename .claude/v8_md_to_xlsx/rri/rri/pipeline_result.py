"""PipelineResult + RRIConfig dataclasses."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from validator.validation_report import Issue

PipelineStatus = Literal["SUCCESS", "FAILED_MAX_ITERS", "FAILED_PARSE", "FAILED_INJECT"]


@dataclass
class Iteration:
    """State captured at each RRI iteration."""
    iter_index: int  # 1, 2, 3
    stage: Literal["PARSE", "VALIDATE", "INJECT", "POST_VALIDATE"]
    issue_count: int
    issues: list[Issue] = field(default_factory=list)
    repaired: bool = False
    repair_explanation: str = ""


@dataclass
class PipelineResult:
    """Final result of a run_pipeline invocation."""
    status: PipelineStatus
    output_path: Path | None = None
    iter_count: int = 0
    iterations: list[Iteration] = field(default_factory=list)
    final_error_count: int = 0
    final_warning_count: int = 0

    @property
    def succeeded(self) -> bool:
        return self.status == "SUCCESS"


@dataclass
class RRIConfig:
    """Configuration for the RRI loop.

    Per validated decision 2026-04-09:
    - reviewer_provider locked to 'claude-subagent' | 'none' (stub)
    - claude-api provider REMOVED (natural context isolation via Task tool)
    - max_iterations HARD CAP at 3 (SELF-REFINE research: diminishing returns)
    """
    max_iterations: int = 3
    reviewer_provider: Literal["claude-subagent", "none"] = "none"
    reviewer_model: str = "claude-sonnet-4"
    iteration_log_dir: Path | None = None
    fail_fast_on_parse: bool = True
