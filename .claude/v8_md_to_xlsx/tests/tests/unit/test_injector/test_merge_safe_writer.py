"""Tests for injector/merge_safe_writer.py — the CRITICAL module of phase-06."""
from __future__ import annotations

import pytest
from openpyxl import Workbook

from injector.merge_safe_writer import (
    MergeRange,
    clear_all_merges,
    insert_rows_safe,
    snapshot_merges,
)


@pytest.mark.unit
class TestMergeRange:
    def test_to_coord(self):
        m = MergeRange(min_col=1, min_row=3, max_col=3, max_row=5)
        assert m.to_coord() == "A3:C5"

    def test_shift_below_insert(self):
        m = MergeRange(min_col=1, min_row=2, max_col=2, max_row=3)
        # Insert 2 rows at idx=5 — merge at rows 2-3 should not move
        shifted = m.shift(insert_idx=5, amount=2)
        assert shifted.min_row == 2
        assert shifted.max_row == 3

    def test_shift_at_or_above_insert(self):
        m = MergeRange(min_col=1, min_row=7, max_col=2, max_row=9)
        # Insert 2 rows at idx=5 — merge at rows 7-9 should become 9-11
        shifted = m.shift(insert_idx=5, amount=2)
        assert shifted.min_row == 9
        assert shifted.max_row == 11

    def test_shift_across_insert(self):
        m = MergeRange(min_col=1, min_row=4, max_col=2, max_row=8)
        # insert at 5 — only max_row shifts (4 stays, 8 → 10)
        shifted = m.shift(insert_idx=5, amount=2)
        assert shifted.min_row == 4
        assert shifted.max_row == 10


@pytest.mark.unit
class TestMergeSnapshot:
    def test_snapshot_and_clear(self):
        wb = Workbook()
        ws = wb.active
        ws.merge_cells("A1:B2")
        ws.merge_cells("C3:D5")
        snap = snapshot_merges(ws)
        assert len(snap) == 2
        clear_all_merges(ws)
        assert len(list(ws.merged_cells.ranges)) == 0


@pytest.mark.unit
class TestInsertRowsSafe:
    def test_merge_below_shifts_correctly(self):
        wb = Workbook()
        ws = wb.active
        # Setup: merge at rows 3-4, another at rows 7-8
        ws.merge_cells("A3:B4")
        ws.merge_cells("A7:B8")
        ws["A3"] = "first"
        ws["A7"] = "second"

        # Insert 2 rows at index 5
        insert_rows_safe(ws, insert_idx=5, count=2)

        # First merge should stay at 3-4
        merges = [str(r) for r in ws.merged_cells.ranges]
        assert "A3:B4" in merges
        # Second merge should have shifted to 9-10
        assert "A9:B10" in merges

    def test_value_preserved_after_shift(self):
        wb = Workbook()
        ws = wb.active
        ws.merge_cells("A5:B6")
        ws["A5"] = "data"
        insert_rows_safe(ws, insert_idx=3, count=2)
        # Value should have moved from A5 to A7
        assert ws["A7"].value == "data"

    def test_zero_count_is_noop(self):
        wb = Workbook()
        ws = wb.active
        ws.merge_cells("A1:B2")
        insert_rows_safe(ws, insert_idx=5, count=0)
        assert "A1:B2" in [str(r) for r in ws.merged_cells.ranges]
