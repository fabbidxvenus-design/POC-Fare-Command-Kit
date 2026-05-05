"""Cell value snapshot helper — compare workbooks by cell content, not binary.

Binary diff on xlsx is useless (timestamps, zip ordering, XML whitespace).
Cell-value snapshots are stable across openpyxl load/save cycles when injector
is deterministic.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from openpyxl.worksheet.worksheet import Worksheet

# Type alias: sheet name → {coord: value}
CellSnapshot = dict[str, dict[str, Any]]


@dataclass
class CellDiff:
    sheet: str
    coord: str
    expected: Any
    actual: Any


def snapshot_sheet(ws: Worksheet, skip_empty: bool = True) -> dict[str, Any]:
    """Extract a {coord: value} dict from a worksheet.

    Skips MergedCell stubs (they carry None anyway — top-left cell holds the value).
    If `skip_empty`, omits cells whose value is None.
    """
    result: dict[str, Any] = {}
    for row in ws.iter_rows():
        for cell in row:
            # Skip MergedCell stubs — their value is always None and top-left
            # cell of the merge range already captured the value.
            if cell.__class__.__name__ == "MergedCell":
                continue
            value = cell.value
            if skip_empty and value is None:
                continue
            result[cell.coordinate] = value
    return result


def snapshot_workbook(wb, skip_empty: bool = True) -> CellSnapshot:
    """Snapshot all sheets in a workbook."""
    return {
        sheet_name: snapshot_sheet(wb[sheet_name], skip_empty=skip_empty)
        for sheet_name in wb.sheetnames
    }


def diff_snapshots(expected: CellSnapshot, actual: CellSnapshot) -> list[CellDiff]:
    """Compare two snapshots. Returns list of differing cells.

    Missing sheets in `actual` count as all-cells-missing diffs.
    Extra cells in `actual` (not in `expected`) count as unexpected additions.
    """
    diffs: list[CellDiff] = []
    all_sheets = set(expected.keys()) | set(actual.keys())
    for sheet in sorted(all_sheets):
        exp_sheet = expected.get(sheet, {})
        act_sheet = actual.get(sheet, {})
        all_coords = set(exp_sheet.keys()) | set(act_sheet.keys())
        for coord in sorted(all_coords):
            exp_val = exp_sheet.get(coord)
            act_val = act_sheet.get(coord)
            if exp_val != act_val:
                diffs.append(CellDiff(sheet=sheet, coord=coord,
                                      expected=exp_val, actual=act_val))
    return diffs
