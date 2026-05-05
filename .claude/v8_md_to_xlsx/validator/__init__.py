"""Schema + cross-sheet + JP validator — validates a Document.

Public API:
    validate(document: Document) -> ValidationReport
"""
from __future__ import annotations

from .schema_validator import validate
from .validation_report import Issue, Severity, ValidationReport

__all__ = ["validate", "Issue", "Severity", "ValidationReport"]
