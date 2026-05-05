"""Post-injection JP linter — scans output cells for full-width digit leaks.

Parser should have normalized these, but sometimes they slip through (e.g.,
cells populated by hand in tests or from non-normalized sources).
"""
from __future__ import annotations

import re
from pathlib import Path

from openpyxl import load_workbook

from validator.validation_report import Issue

_ZENKAKU_DIGIT_PATTERN = re.compile(r"[０-９]")

# Sheets + column ranges that must contain half-width digits only
NUMERIC_CELL_TARGETS = {
    "画面項目一覧": [("E", "G"), ("AG", "AJ")],  # NO, 桁数, 小数桁
    "項目制御仕様": [("E", "G")],
    "バリデーション仕様": [("A", "C"), ("AE", "AH")],  # NO, メッセージID
    "SQL定義": [("A", "C")],  # SQL-ID
}


def _col_in_range(col: str, start: str, end: str) -> bool:
    from openpyxl.utils.cell import column_index_from_string
    c = column_index_from_string(col)
    return column_index_from_string(start) <= c <= column_index_from_string(end)


def check_numeric_cells_halfwidth(output_path: Path) -> list[Issue]:
    """Scan numeric cells in target sheets for full-width digits."""
    issues: list[Issue] = []
    wb = load_workbook(output_path, keep_vba=False)
    for sheet_name, ranges in NUMERIC_CELL_TARGETS.items():
        if sheet_name not in wb.sheetnames:
            continue
        ws = wb[sheet_name]
        for row in ws.iter_rows(min_row=5):  # skip header region
            for cell in row:
                if cell.__class__.__name__ == "MergedCell":
                    continue
                if cell.value is None or not isinstance(cell.value, str):
                    continue
                if not _ZENKAKU_DIGIT_PATTERN.search(cell.value):
                    continue
                col_letter = "".join(c for c in cell.coordinate if c.isalpha())
                if not any(_col_in_range(col_letter, s, e) for s, e in ranges):
                    continue
                issues.append(Issue(
                    id="JP-LINT-OUT-01",
                    severity="WARNING",
                    sheet=sheet_name,
                    field_path=cell.coordinate,
                    message=f"Full-width digit in numeric cell: {cell.value!r}",
                    repair_hint="Parser normalizer should convert ０-９ → 0-9",
                ))
    return issues
