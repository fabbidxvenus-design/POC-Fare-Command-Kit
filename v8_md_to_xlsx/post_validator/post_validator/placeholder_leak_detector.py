"""Placeholder leak detector — flags cells still containing `{{` or `}}`.

Phase-01 template uses `{{placeholder}}` seed rows for LLM few-shot examples.
The injector MUST overwrite these during write. If any output cell still
has `{{` or `}}`, it's a bug — the sheet writer didn't cover that cell.

This is an ERROR-severity check per validated decision 2026-04-09.
"""
from __future__ import annotations

from pathlib import Path

from openpyxl import load_workbook

from validator.validation_report import Issue


def detect_placeholder_leaks(output_path: Path) -> list[Issue]:
    """Scan every cell in the output workbook for residual `{{` / `}}` markers.

    Returns a list of ERROR-severity issues, one per leaking cell.
    """
    issues: list[Issue] = []
    wb = load_workbook(output_path, keep_vba=False)
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        for row in ws.iter_rows():
            for cell in row:
                if cell.__class__.__name__ == "MergedCell":
                    continue
                value = cell.value
                if value is None:
                    continue
                if not isinstance(value, str):
                    continue
                if "{{" in value or "}}" in value:
                    issues.append(Issue(
                        id="LEAK-001",
                        severity="ERROR",
                        sheet=sheet_name,
                        field_path=cell.coordinate,
                        message=f"Placeholder leak in cell: {value!r}",
                        repair_hint=(
                            "Injector sheet writer missed this cell. "
                            "Add overwrite logic for the affected column."
                        ),
                    ))
    return issues
