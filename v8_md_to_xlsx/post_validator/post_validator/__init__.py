"""Post-validator — checks output.xlsx against template.xlsx after injection.

Public API:
    post_validate(output_path, template_path) -> PostValidationReport
"""
from __future__ import annotations

from .orchestrator import post_validate, PostValidationReport

__all__ = ["post_validate", "PostValidationReport"]
