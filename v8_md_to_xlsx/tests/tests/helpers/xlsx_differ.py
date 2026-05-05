"""xlsx workbook diff helper — compares styles and merges across two workbooks.

Used by:
- phase-02 smoke test (check workbook reloads cleanly after no-op save)
- phase-07 post-validator (style drift detection after injection)
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from openpyxl.workbook.workbook import Workbook
from openpyxl.worksheet.worksheet import Worksheet


@dataclass
class StyleDiff:
    sheet: str
    coord: str
    dimension: str  # "font" | "fill" | "border" | "alignment"
    expected: str
    actual: str


@dataclass
class MergeDiff:
    sheet: str
    expected_count: int
    actual_count: int


@dataclass
class WorkbookDiff:
    sheet_additions: list[str]
    sheet_removals: list[str]
    style_diffs: list[StyleDiff]
    merge_diffs: list[MergeDiff]

    @property
    def has_diffs(self) -> bool:
        return bool(
            self.sheet_additions
            or self.sheet_removals
            or self.style_diffs
            or self.merge_diffs
        )


def _font_key(cell) -> str:
    f = cell.font
    return f"{f.name}|{f.size}|{f.bold}|{f.italic}|{f.color and f.color.rgb}"


def _fill_key(cell) -> str:
    f = cell.fill
    return f"{f.patternType}|{f.fgColor and f.fgColor.rgb}|{f.bgColor and f.bgColor.rgb}"


def _border_key(cell) -> str:
    b = cell.border
    parts = []
    for side_name in ("left", "right", "top", "bottom"):
        side = getattr(b, side_name)
        parts.append(f"{side_name}={side.style}" if side else f"{side_name}=none")
    return "|".join(parts)


def _align_key(cell) -> str:
    a = cell.alignment
    return f"{a.horizontal}|{a.vertical}|{a.wrap_text}"


def diff_sheet_styles(exp_ws: Worksheet, act_ws: Worksheet,
                      sample_coords: list[str] | None = None) -> list[StyleDiff]:
    """Compare styles at specific coordinates (or a sampled subset if None)."""
    diffs: list[StyleDiff] = []
    coords = sample_coords or [c.coordinate for row in exp_ws.iter_rows()
                                for c in row if c.value is not None][:50]
    for coord in coords:
        exp_c = exp_ws[coord]
        act_c = act_ws[coord] if coord in act_ws else None
        if act_c is None:
            continue
        if exp_c.__class__.__name__ == "MergedCell":
            continue
        for dim, key_fn in (
            ("font", _font_key), ("fill", _fill_key),
            ("border", _border_key), ("alignment", _align_key),
        ):
            exp_k = key_fn(exp_c)
            act_k = key_fn(act_c)
            if exp_k != act_k:
                diffs.append(StyleDiff(sheet=exp_ws.title, coord=coord,
                                       dimension=dim, expected=exp_k, actual=act_k))
    return diffs


def diff_workbooks(expected: Workbook, actual: Workbook,
                   sample_coords: dict[str, list[str]] | None = None) -> WorkbookDiff:
    """Compare two workbooks across sheets, styles, and merges."""
    exp_sheets = set(expected.sheetnames)
    act_sheets = set(actual.sheetnames)
    additions = sorted(act_sheets - exp_sheets)
    removals = sorted(exp_sheets - act_sheets)

    style_diffs: list[StyleDiff] = []
    merge_diffs: list[MergeDiff] = []

    for sheet in sorted(exp_sheets & act_sheets):
        exp_ws = expected[sheet]
        act_ws = actual[sheet]
        coords = sample_coords.get(sheet) if sample_coords else None
        style_diffs.extend(diff_sheet_styles(exp_ws, act_ws, coords))
        exp_m = len(exp_ws.merged_cells.ranges)
        act_m = len(act_ws.merged_cells.ranges)
        if exp_m != act_m:
            merge_diffs.append(MergeDiff(sheet=sheet, expected_count=exp_m,
                                         actual_count=act_m))

    return WorkbookDiff(
        sheet_additions=additions,
        sheet_removals=removals,
        style_diffs=style_diffs,
        merge_diffs=merge_diffs,
    )
