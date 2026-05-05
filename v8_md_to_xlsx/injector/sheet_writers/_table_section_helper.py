"""Shared helper for writing a table-section sheet.

Every data-bearing sheet follows the same pattern:
1. Resolve NR_*_TABLE_START → (sheet_name, start_row)
2. If entries empty → clear all placeholder cells (no leaks!)
3. Else → expand rows via insert_rows_safe if needed, write values

This helper DRYs up 7 near-identical writers into a single function.
"""
from __future__ import annotations

from typing import Any, Callable

from openpyxl.utils.cell import column_index_from_string

from ..merge_safe_writer import insert_rows_safe
from ..named_range_resolver import resolve
from ..row_writer import write_row
from ..template_loader import WorkbookContext

SEED_ROWS = 3  # template has 3 placeholder rows per phase-01


def _col_idx(letter: str) -> int:
    return column_index_from_string(letter)


def clear_placeholder_rows(
    ws,
    start_row: int,
    col_letters: list[str],
    n_rows: int = SEED_ROWS,
) -> None:
    """Overwrite placeholder cells with None so phase-07 leak detector passes."""
    for i in range(n_rows):
        row = start_row + i
        for col_letter in col_letters:
            coord = f"{col_letter}{row}"
            if ws[coord].__class__.__name__ != "MergedCell":
                ws[coord] = None


def write_table_section(
    ctx: WorkbookContext,
    nr_name: str,
    entries: list[Any],
    col_map: dict[str, str],
    value_extractor: Callable[[Any], dict[str, Any]],
    max_col: int = 49,
    dedup_section_field: str | None = None,
    section_merge_end_col: str | None = None,
) -> None:
    """Write a list of entries to a data table sheet.

    Args:
        ctx: WorkbookContext from template_loader
        nr_name: Named Range pointing at the first data row (e.g., NR_SQL_TABLE_START)
        entries: list of model entries (e.g., doc.sql.entries)
        col_map: {field_name: column_letter} — maps entry field names to column letters
        value_extractor: callable(entry) → dict of {field_name: value}
        max_col: max column to clone styles for (bounded to sheet width)
        dedup_section_field: field name to deduplicate (merge cells vertically)
        section_merge_end_col: end column letter for section merge range (e.g., "D" for A:D)

    Behavior:
    - Empty entries → clear all 3 placeholder rows (rows start_row..start_row+2)
      on every column in col_map → NO placeholder leaks
    - N entries ≤ SEED_ROWS → write in-place (rows start_row..start_row+N-1)
    - N entries > SEED_ROWS → insert_rows_safe for extras, then write all N rows
    """
    sheet_name, start_coord = resolve(ctx.nr_index, nr_name)
    ws = ctx.wb[sheet_name]
    start_row = int("".join(c for c in start_coord if c.isdigit()))

    if not entries:
        clear_placeholder_rows(ws, start_row, list(col_map.values()))
        return

    # Overflow: grow the template's 3-row seed block if we have more entries
    needed = len(entries)
    if needed > SEED_ROWS:
        extra = needed - SEED_ROWS
        insert_rows_safe(ws, start_row + SEED_ROWS, extra)
        ctx.added_rows[sheet_name] = ctx.added_rows.get(sheet_name, 0) + extra

    # Also clear any placeholder cells at rows BEYOND what we fill
    # (entries < SEED_ROWS case: 1 entry → rows 2-3 still have placeholders)
    if needed < SEED_ROWS:
        clear_placeholder_rows(
            ws, start_row + needed, list(col_map.values()),
            n_rows=SEED_ROWS - needed,
        )

    _last_section_val: list[Any] = [None]
    _section_start_row: int | None = None  # Track where current section starts
    
    for i, entry in enumerate(entries):
        row_values = value_extractor(entry)
        # Dedup section field:
        # - First entry of each section: write actual section value
        # - Subsequent entries in same section: None (dedup)
        if dedup_section_field and dedup_section_field in row_values:
            cur = row_values[dedup_section_field]
            if cur != _last_section_val[0]:
                # Section boundary detected
                # Merge previous section if it had multiple rows
                if _section_start_row is not None and i > 0:
                    section_end_row = start_row + i - 1
                    if section_end_row > _section_start_row:
                        # Merge cells for previous section
                        section_col_start = col_map[dedup_section_field]
                        section_col_end = section_merge_end_col or section_col_start
                        merge_range = f"{section_col_start}{_section_start_row}:{section_col_end}{section_end_row}"
                        try:
                            ws.merge_cells(merge_range)
                        except Exception:  # noqa: BLE001
                            pass  # Already merged or invalid range
                
                # Start new section
                _last_section_val[0] = cur
                _section_start_row = start_row + i
            else:
                # Same section - write None for deduplication
                row_values = {**row_values, dedup_section_field: None}
        # CRITICAL: include None values so placeholder text is overwritten.
        # Skipping None would leave `{{placeholder}}` in cells where the
        # entry's field is optional/missing — triggering phase-07 leak error.
        col_values = {
            _col_idx(col_map[field]): value
            for field, value in row_values.items()
            if field in col_map
        }
        # Clone from start_row for all rows except the first one (which IS start_row)
        # This preserves merge patterns across all data rows
        template_row = start_row if i > 0 else None
        
        # If we have a section field that will be merged vertically, skip cloning
        # horizontal merges for those columns to avoid conflicts
        skip_cols_range = None
        if dedup_section_field and section_merge_end_col:
            section_col_start_idx = column_index_from_string(col_map[dedup_section_field])
            section_col_end_idx = column_index_from_string(section_merge_end_col)
            skip_cols_range = (section_col_start_idx, section_col_end_idx)
        
        write_row(ws, start_row + i, col_values,
                  template_row=template_row, max_col=max_col,
                  skip_cols_range=skip_cols_range)
    
    # Merge the last section if it had multiple rows
    if dedup_section_field and _section_start_row is not None and len(entries) > 0:
        section_end_row = start_row + len(entries) - 1
        if section_end_row > _section_start_row:
            section_col_start = col_map[dedup_section_field]
            section_col_end = section_merge_end_col or section_col_start
            
            # IMPORTANT: Unmerge any horizontal merges in the section column range first
            # to avoid conflicts with vertical merge
            for row in range(_section_start_row, section_end_row + 1):
                for mr in list(ws.merged_cells.ranges):
                    if (mr.min_row == row and mr.max_row == row and
                        mr.min_col >= column_index_from_string(section_col_start) and
                        mr.max_col <= column_index_from_string(section_col_end)):
                        try:
                            ws.unmerge_cells(str(mr))
                        except Exception:  # noqa: BLE001
                            pass
            
            # Now merge vertically
            merge_range = f"{section_col_start}{_section_start_row}:{section_col_end}{section_end_row}"
            try:
                ws.merge_cells(merge_range)
            except Exception:  # noqa: BLE001
                pass  # Already merged or invalid range
