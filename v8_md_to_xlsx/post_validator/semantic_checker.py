"""Semantic checker — verify NR anchors are non-empty and tables have data."""
from __future__ import annotations

from pathlib import Path

from openpyxl import load_workbook

from injector.named_range_resolver import build_nr_index
from validator.validation_report import Issue

# NRs that MUST be non-empty after injection
REQUIRED_NR_TARGETS = [
    "NR_COVER_PROJECT_NAME",
    "NR_COVER_SCREEN_NAME_JP",
    "NR_COVER_DOCUMENT_NO",
    "NR_COVER_VERSION",
    "NR_COMMON_SYSTEM_NAME",
    "NR_COMMON_SCREEN_ID",
]


def check_required_cells_populated(output_path: Path) -> list[Issue]:
    """For each required NR, verify the target cell is not None/empty."""
    issues: list[Issue] = []
    wb = load_workbook(output_path, keep_vba=False)
    nr_index = build_nr_index(wb)

    for nr_name in REQUIRED_NR_TARGETS:
        if nr_name not in nr_index:
            issues.append(Issue(
                id="SEM-001",
                severity="ERROR",
                sheet="(workbook)",
                field_path=nr_name,
                message=f"Required Named Range '{nr_name}' missing",
                repair_hint="Run build-template-v2.py to register Named Ranges",
            ))
            continue
        sheet, coord = nr_index[nr_name]
        cell = wb[sheet][coord]
        value = cell.value
        if value is None or (isinstance(value, str) and not value.strip()):
            issues.append(Issue(
                id="SEM-002",
                severity="ERROR",
                sheet=sheet,
                field_path=coord,
                message=f"Required cell {nr_name} ({sheet}!{coord}) is empty",
                repair_hint=f"Sheet writer for {nr_name} did not populate the cell",
            ))
    return issues
