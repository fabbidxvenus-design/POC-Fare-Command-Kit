"""Post-validator orchestrator — runs all output checks."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from validator.validation_report import Issue

from .jp_output_linter import check_numeric_cells_halfwidth
from .placeholder_leak_detector import detect_placeholder_leaks
from .semantic_checker import check_required_cells_populated
from .style_differ import check_font_preserved, check_merge_count_drift


@dataclass
class PostValidationReport:
    """Aggregated post-injection validation findings."""
    placeholder_leaks: list[Issue] = field(default_factory=list)
    semantic_issues: list[Issue] = field(default_factory=list)
    style_issues: list[Issue] = field(default_factory=list)
    jp_lint_issues: list[Issue] = field(default_factory=list)

    @property
    def all_issues(self) -> list[Issue]:
        return (
            self.placeholder_leaks
            + self.semantic_issues
            + self.style_issues
            + self.jp_lint_issues
        )

    @property
    def passed(self) -> bool:
        return not any(i.severity == "ERROR" for i in self.all_issues)

    @property
    def error_count(self) -> int:
        return sum(1 for i in self.all_issues if i.severity == "ERROR")


def post_validate(
    output_path: Path,
    template_path: Path,
    exclude_sheets: set[str] | None = None,
) -> PostValidationReport:
    """Run all post-injection checks on a generated output.xlsx.

    Args:
        output_path: the injected xlsx
        template_path: original template for style diff reference
        exclude_sheets: sheets to skip in merge-count drift check (sheets
            where injector intentionally added rows)

    Returns:
        PostValidationReport with all findings categorized.
    """
    report = PostValidationReport()
    report.placeholder_leaks = detect_placeholder_leaks(output_path)
    report.semantic_issues = check_required_cells_populated(output_path)
    report.style_issues = check_merge_count_drift(
        output_path, template_path, exclude_sheets=exclude_sheets,
    ) + check_font_preserved(output_path, template_path)
    report.jp_lint_issues = check_numeric_cells_halfwidth(output_path)
    return report
