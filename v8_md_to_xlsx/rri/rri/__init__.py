"""RRI (Generate → Review → Repair) orchestrator with hard-capped iteration loop.

Public API:
    run_pipeline(md_path, template_path, output_path, config) -> PipelineResult
"""
from __future__ import annotations

from .orchestrator import run_pipeline
from .pipeline_result import Iteration, PipelineResult, RRIConfig

__all__ = ["run_pipeline", "PipelineResult", "Iteration", "RRIConfig"]
