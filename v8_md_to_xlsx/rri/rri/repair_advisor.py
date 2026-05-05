"""Repair advisor — builds a structured repair prompt from validation issues.

The prompt bundles: current Document JSON, the issues list, and relevant
schema excerpts. It is consumed by the LLM reviewer to produce a patched
Document.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from validator.validation_report import Issue


@dataclass
class RepairPrompt:
    """Structured prompt for LLM reviewer."""
    document_json: str
    issues_summary: list[dict[str, str]]
    schema_excerpt: str
    instructions: str


def summarize_issues(issues: list[Issue]) -> list[dict[str, str]]:
    """Compact each Issue into a {id, severity, path, message, hint} dict."""
    return [
        {
            "id": i.id,
            "severity": i.severity,
            "sheet": i.sheet,
            "field_path": i.field_path,
            "message": i.message,
            "repair_hint": i.repair_hint,
        }
        for i in issues
        if i.severity == "ERROR"  # Only ERRORs trigger repair
    ]


def build_repair_prompt(
    document_dict: dict[str, Any],
    issues: list[Issue],
    schema_excerpt: str = "",
) -> RepairPrompt:
    """Assemble a structured repair prompt.

    Args:
        document_dict: Document.model_dump() output
        issues: validation issues from phase-05 ValidationReport
        schema_excerpt: optional schema subset relevant to affected fields
    """
    import json

    return RepairPrompt(
        document_json=json.dumps(document_dict, ensure_ascii=False, indent=2),
        issues_summary=summarize_issues(issues),
        schema_excerpt=schema_excerpt,
        instructions=(
            "You are an independent reviewer fixing Japanese design doc data. "
            "Examine the ISSUES, then produce a PATCHED_DOCUMENT matching the "
            "same JSON shape as DOCUMENT but with each ERROR-severity issue "
            "resolved. Preserve Japanese characters exactly. Do NOT add fields "
            "not in the schema. Respond ONLY with JSON — no prose."
        ),
    )
