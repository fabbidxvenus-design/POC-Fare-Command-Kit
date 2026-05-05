"""Row writer — write values to a row, cloning styles from a template seed row.

Handles MergedCell stubs correctly (skips them — only top-left is writable).
"""
from __future__ import annotations

from openpyxl.worksheet.worksheet import Worksheet

from .cell_style_cloner import clone_row_styles


def _is_writable(ws: Worksheet, row: int, col: int) -> bool:
    """Return True if the cell at (row, col) is not a MergedCell stub."""
    cell = ws.cell(row=row, column=col)
    return cell.__class__.__name__ != "MergedCell"


def write_row(
    ws: Worksheet,
    target_row: int,
    col_values: dict[int, object],
    template_row: int | None = None,
    max_col: int = 70,
    skip_cols_range: tuple[int, int] | None = None,
) -> None:
    """Write values at `target_row` for every (col → value) in col_values.

    If `template_row` is given, clone styles from it to `target_row` first.
    Skips MergedCell stubs silently.
    
    Args:
        ws: Worksheet
        target_row: Row number to write to
        col_values: Dictionary mapping column index to value
        template_row: Optional template row to clone styles from
        max_col: Maximum column to clone
        skip_cols_range: Tuple of (min_col, max_col) to skip when cloning merges
    """
    if template_row is not None and template_row != target_row:
        clone_row_styles(ws, template_row, target_row, max_col=max_col,
                        skip_cols_range=skip_cols_range)

    for col, value in col_values.items():
        if _is_writable(ws, target_row, col):
            # IMPORTANT: use explicit attribute assignment, NOT the value
            # kwarg. openpyxl's ws.cell(row, col, value=None) is a no-op
            # (keeps prior value). Explicit .value = None clears the cell —
            # critical for overwriting placeholder text.
            cell = ws.cell(row=target_row, column=col)
            cell.value = value
