"""ValidationReport + Issue dataclasses — structured output for RRI consumption.

Issue structure is the contract between validator and RRI repair advisor.
Do not change fields without updating phase-09 repair_advisor.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

Severity = Literal["ERROR", "WARNING", "INFO"]

_SEVERITY_ORDER = {"ERROR": 0, "WARNING": 1, "INFO": 2}


@dataclass
class Issue:
    """A single validation finding.

    Fields:
        id: rule id (e.g., "CSI-001", "V-ITEM-003", "JP-LINT-01")
        severity: ERROR | WARNING | INFO
        sheet: affected sheet name (JP)
        field_path: Pydantic-style path like "item_list.entries[3].item_name"
        message: human-readable description
        repair_hint: machine-actionable hint for RRI (optional)
    """
    id: str
    severity: Severity
    sheet: str
    field_path: str
    message: str
    repair_hint: str = ""


@dataclass
class ValidationReport:
    """Full validation result for a Document."""
    issues: list[Issue] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        """True if no ERROR-severity issues."""
        return not any(i.severity == "ERROR" for i in self.issues)

    @property
    def error_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == "ERROR")

    @property
    def warning_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == "WARNING")

    @property
    def info_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == "INFO")

    def sorted_issues(self) -> list[Issue]:
        """Return issues ordered by severity (ERROR first), then id, then path."""
        return sorted(
            self.issues,
            key=lambda i: (_SEVERITY_ORDER[i.severity], i.id, i.field_path),
        )

    def add(self, issue: Issue) -> None:
        self.issues.append(issue)

    def extend(self, issues: list[Issue]) -> None:
        self.issues.extend(issues)
