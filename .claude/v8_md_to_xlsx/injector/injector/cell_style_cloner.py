"""Clone font, fill, border, alignment, number_format from one cell to another.

Used by row_writer to propagate styles from a template seed row to newly
inserted rows. Critical for style preservation across the 198-merge template.
"""
from __future__ import annotations

from copy import copy as _copy

from openpyxl.cell.cell import Cell
from openpyxl.worksheet.worksheet import Worksheet


def clone_cell_style(src: Cell, dst: Cell) -> None:
    """Copy all styling (not value) from src to dst cell.

    Uses copy.copy on each style attribute because openpyxl styles are
    StyleProxy objects that cannot be shared across cells.
    """
    if not src.has_style:
        return
    dst.font = _copy(src.font)
    dst.fill = _copy(src.fill)
    dst.alignment = _copy(src.alignment)
    dst.border = _copy(src.border)
    dst.number_format = src.number_format
    dst.protection = _copy(src.protection)


def clone_row_styles(ws: Worksheet, src_row: int, dst_row: int, max_col: int = 70,
                     skip_cols_range: tuple[int, int] | None = None) -> None:
    """Clone entire row of styles from src_row to dst_row, including merge patterns.
    
    Args:
        ws: Worksheet
        src_row: Source row number
        dst_row: Destination row number
        max_col: Maximum column to clone
        skip_cols_range: Tuple of (min_col, max_col) to skip when cloning merges
    """
    # Clone cell styles
    for col in range(1, max_col + 1):
        src = ws.cell(row=src_row, column=col)
        dst = ws.cell(row=dst_row, column=col)
        clone_cell_style(src, dst)
    
    # Clone row height
    if src_row in ws.row_dimensions:
        ws.row_dimensions[dst_row].height = ws.row_dimensions[src_row].height
    
    # Unmerge any existing merges in dst_row first to avoid conflicts
    merges_to_remove = []
    for mr in list(ws.merged_cells.ranges):
        if mr.min_row == dst_row and mr.max_row == dst_row:
            merges_to_remove.append(str(mr))
    for mr_str in merges_to_remove:
        try:
            ws.unmerge_cells(mr_str)
        except Exception:  # noqa: BLE001
            pass
    
    # Clone merge patterns from src_row to dst_row
    merges_to_add = []
    for mr in list(ws.merged_cells.ranges):
        # If this merge is entirely within src_row (horizontal merge), clone it to dst_row
        if mr.min_row == src_row and mr.max_row == src_row:
            # Skip if this merge overlaps with skip_cols_range
            if skip_cols_range:
                skip_min, skip_max = skip_cols_range
                # Check if merge overlaps with skip range
                if not (mr.max_col < skip_min or mr.min_col > skip_max):
                    continue  # Skip this merge
            merges_to_add.append((mr.min_col, mr.max_col))
    
    # Apply the cloned merges to dst_row
    for min_col, max_col_merge in merges_to_add:
        try:
            ws.merge_cells(start_row=dst_row, start_column=min_col,
                          end_row=dst_row, end_column=max_col_merge)
        except Exception:  # noqa: BLE001
            pass  # Merge may already exist or overlap
