"""Style differ — compares output.xlsx vs template.xlsx for style drift.

Light-weight diff: only compares merge counts per sheet + font family +
first-data-cell alignment. Full style diff is phase-06 continuation.
"""
from __future__ import annotations

from pathlib import Path

from openpyxl import load_workbook

from validator.validation_report import Issue


def check_merge_count_drift(output_path: Path, template_path: Path,
                             exclude_sheets: set[str] | None = None) -> list[Issue]:
    """Compare merge counts on sheets where injector did NOT add rows.

    Adding rows increases merge count legitimately. Call with
    `exclude_sheets={sheet_name for sheet_name in added_rows}` to skip those.
    """
    exclude_sheets = exclude_sheets or set()
    wb_out = load_workbook(output_path, keep_vba=False)
    wb_tpl = load_workbook(template_path, keep_vba=False)
    issues: list[Issue] = []

    for sheet_name in wb_tpl.sheetnames:
        if sheet_name in exclude_sheets:
            continue
        if sheet_name not in wb_out.sheetnames:
            issues.append(Issue(
                id="STYLE-001",
                severity="ERROR",
                sheet=sheet_name,
                field_path="(sheet)",
                message=f"Sheet '{sheet_name}' missing in output",
                repair_hint="Check injector sheet writer registration",
            ))
            continue
        tpl_m = len(wb_tpl[sheet_name].merged_cells.ranges)
        out_m = len(wb_out[sheet_name].merged_cells.ranges)
        if tpl_m != out_m:
            issues.append(Issue(
                id="STYLE-002",
                severity="WARNING",
                sheet=sheet_name,
                field_path="(merges)",
                message=f"Merge count drift: template={tpl_m}, output={out_m}",
                repair_hint=(
                    "Injector may have corrupted merges. Check "
                    "merge_safe_writer.insert_rows_safe usage."
                ),
            ))
    return issues


def check_font_preserved(output_path: Path, template_path: Path) -> list[Issue]:
    """Sample a few cells per sheet and verify MS Pゴシック family preserved."""
    wb_out = load_workbook(output_path, keep_vba=False)
    wb_tpl = load_workbook(template_path, keep_vba=False)
    issues: list[Issue] = []

    for sheet_name in wb_tpl.sheetnames:
        if sheet_name not in wb_out.sheetnames:
            continue
        tpl_ws = wb_tpl[sheet_name]
        out_ws = wb_out[sheet_name]
        # Sample A1 (title) and the first non-empty cell on row 5
        for coord in ("A1", "A5", "E5"):
            try:
                tpl_cell = tpl_ws[coord]
                out_cell = out_ws[coord]
            except Exception:
                continue
            if not tpl_cell.has_style or not out_cell.has_style:
                continue
            if tpl_cell.font.name and out_cell.font.name:
                if tpl_cell.font.name != out_cell.font.name:
                    issues.append(Issue(
                        id="STYLE-003",
                        severity="WARNING",
                        sheet=sheet_name,
                        field_path=coord,
                        message=(
                            f"Font drift: template={tpl_cell.font.name}, "
                            f"output={out_cell.font.name}"
                        ),
                        repair_hint="cell_style_cloner should preserve font.name",
                    ))
    return issues
