"""Merge-safe row insertion — the CRITICAL module of phase-06.

openpyxl's insert_rows() does NOT shift merged ranges. If you insert a row
at idx=5 on a sheet with a merge spanning rows 3-4 and 7-8, the merge at 7-8
stays at 7-8 (doesn't move to 8-9). This corrupts the layout.

Solution: snapshot all merges → unmerge all → insert rows → re-merge with
shifted row indices.
"""
from __future__ import annotations

from dataclasses import dataclass

from openpyxl.utils.cell import range_boundaries
from openpyxl.worksheet.worksheet import Worksheet


@dataclass
class MergeRange:
    min_col: int
    min_row: int
    max_col: int
    max_row: int

    def to_coord(self) -> str:
        from openpyxl.utils import get_column_letter
        return (
            f"{get_column_letter(self.min_col)}{self.min_row}:"
            f"{get_column_letter(self.max_col)}{self.max_row}"
        )

    def shift(self, insert_idx: int, amount: int) -> "MergeRange":
        """Return a new MergeRange with rows >= insert_idx shifted by amount."""
        def _shift(row: int) -> int:
            return row + amount if row >= insert_idx else row
        return MergeRange(
            min_col=self.min_col,
            min_row=_shift(self.min_row),
            max_col=self.max_col,
            max_row=_shift(self.max_row),
        )


def snapshot_merges(ws: Worksheet) -> list[MergeRange]:
    """Capture all merge ranges as MergeRange objects."""
    snapshot: list[MergeRange] = []
    for rng in list(ws.merged_cells.ranges):
        min_col, min_row, max_col, max_row = range_boundaries(str(rng))
        snapshot.append(MergeRange(
            min_col=min_col, min_row=min_row,
            max_col=max_col, max_row=max_row,
        ))
    return snapshot


def clear_all_merges(ws: Worksheet) -> None:
    """Unmerge every merged range on the sheet."""
    for rng in list(ws.merged_cells.ranges):
        ws.unmerge_cells(str(rng))


def restore_merges(ws: Worksheet, merges: list[MergeRange]) -> None:
    """Re-apply merges from a snapshot. Skips single-cell degenerate ranges."""
    for m in merges:
        if m.min_row == m.max_row and m.min_col == m.max_col:
            continue
        try:
            ws.merge_cells(m.to_coord())
        except Exception:  # noqa: BLE001
            # Range may already exist or be invalid after shifting — best effort
            pass


def insert_rows_safe(ws: Worksheet, insert_idx: int, count: int) -> None:
    """Insert `count` rows at `insert_idx`, preserving + shifting merges.

    Algorithm:
    1. Snapshot all merges
    2. Unmerge all
    3. insert_rows (now safe — nothing to corrupt)
    4. Re-merge using shifted coordinates
    """
    if count <= 0:
        return
    merges = snapshot_merges(ws)
    clear_all_merges(ws)
    ws.insert_rows(insert_idx, amount=count)
    shifted = [m.shift(insert_idx, count) for m in merges]
    restore_merges(ws, shifted)
