"""Top-level validator orchestrator — runs all gates in order.

Gate order (fail-fast semantics):
    1. Pydantic type check (already done at Document construction time)
    2. Business rules (value-level checks)
    3. Cross-sheet integrity (CSI-001..005)
    4. JP linting (output quality)
"""
from __future__ import annotations

from models import Document

from . import business_rule_validator, cross_sheet_validator, jp_linter
from .validation_report import ValidationReport


def validate(document: Document) -> ValidationReport:
    """Run full validation pipeline on a Document.

    Returns:
        ValidationReport with all issues found across gates.
        Use `report.passed` to check if there are any ERRORs.
    """
    report = ValidationReport()

    # Gate 2: Business rules (per-entry checks)
    report.extend(business_rule_validator.run_all(document))

    # Gate 3: Cross-sheet integrity
    report.extend(cross_sheet_validator.run_all(document))

    # Gate 4: JP linting
    report.extend(jp_linter.run_all(document))

    return report
