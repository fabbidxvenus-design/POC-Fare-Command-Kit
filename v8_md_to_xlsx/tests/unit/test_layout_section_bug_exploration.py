"""Bug condition exploration tests for layout-section-dynamic-rendering.

This test file contains a Hypothesis property test that verifies unused section
title cells (col A) are None after calling write_layout() with fewer than 3 sections.

CRITICAL: This test is EXPECTED TO FAIL on unfixed code.
A failure (counterexample found) confirms the bug exists and is the SUCCESS condition.

The bug: in write_layout(), the `else` branch (no data for section) clears item
cells but does NOT clear the section title row (column A). So when a screen has
only 1 or 2 sections, the unused S2/S3 title cells still contain template
placeholder text instead of None.

**Validates: Requirements 2.1, 2.2**
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from openpyxl import Workbook

from models.sheets.item_list import ItemEntry, ItemList
from models.enums import ComponentType, DataType
from injector.sheet_writers.layout_writer import write_layout, _SECTION_DEFS
from injector.template_loader import WorkbookContext

# Column A = 1
_COL_A = 1

# Section title rows from _SECTION_DEFS
_TITLE_ROWS = {key: defn["title"] for key, defn in _SECTION_DEFS.items()}
# S1=28, S2=38, S3=47


def _make_workbook_context(n_sections: int) -> WorkbookContext:
    """Build a minimal WorkbookContext with placeholder text in section title cells.

    Simulates the template state: each section title cell has a placeholder string
    (as it would in the real template.xlsx before write_layout() is called).
    """
    wb = Workbook()

    # Create the 画面レイアウト sheet
    layout_ws = wb.active
    layout_ws.title = "画面レイアウト"

    # Pre-fill section title cells with placeholder text (simulating template state)
    for key, defn in _SECTION_DEFS.items():
        layout_ws.cell(row=defn["title"], column=_COL_A).value = f"■ {key}: テンプレートプレースホルダー"

    # Create the 画面項目一覧 sheet (needed by write_layout for screen_name_jp)
    item_list_ws = wb.create_sheet("画面項目一覧")
    item_list_ws["Q2"] = "テスト画面"

    ctx = WorkbookContext(
        wb=wb,
        nr_index={},
        template_path=Path("fake_template.xlsx"),
    )
    return ctx


def _make_item_list(n_sections: int) -> ItemList:
    """Build an ItemList with n_sections groups, each with 1 item."""
    section_names = ["検索条件エリア", "一覧グリッドエリア", "編集フォームエリア"]
    entries = []
    for i in range(n_sections):
        entries.append(
            ItemEntry(
                section=section_names[i],
                no=i + 1,
                item_name=f"テスト項目{i + 1}",
                component_type="TextInput",
                data_type="String",
            )
        )
    return ItemList(entries=entries)


def _make_layout():
    """Build a minimal Layout object."""
    from models.sheets.layout import Layout
    return Layout(
        screen_type=None,
        purpose=None,
        functions=[],
        business_rules=[],
        screen_composition=[],
        screen_transitions=[],
    )


@pytest.mark.unit
class TestBugConditionExploration:
    """Bug condition exploration — EXPECTED TO FAIL on unfixed code.

    **Validates: Requirements 2.1, 2.2**

    These tests assert the EXPECTED (correct) behavior: after calling write_layout()
    with N < 3 sections, unused section title cells (col A) must be None.

    On UNFIXED code these tests FAIL because:
    - The `else` branch in write_layout() only clears item cells (AF/AP columns)
    - It does NOT clear the section title cell (col A)
    - So the template placeholder text remains in unused title cells

    That failure IS the success case: it proves the bug exists.
    """

    @given(st.integers(min_value=1, max_value=2))
    @settings(max_examples=10)
    def test_unused_section_title_cells_are_none(self, n_sections: int) -> None:
        """Property P3: Unused section title cells (col A) must be None.

        **Validates: Requirements 2.1, 2.2**

        For any screen with N in [1, 2] sections, the title cells for sections
        beyond N must be None after write_layout() is called.

        This test MUST FAIL on current (unfixed) code because the else branch
        does not clear the section title row.
        """
        ctx = _make_workbook_context(n_sections)
        item_list = _make_item_list(n_sections)
        layout = _make_layout()

        write_layout(ctx, layout, item_list)

        ws = ctx.wb["画面レイアウト"]
        section_keys = list(_SECTION_DEFS.keys())  # ["S1", "S2", "S3"]

        # Sections beyond n_sections should have None title cells
        for i in range(n_sections, len(section_keys)):
            key = section_keys[i]
            title_row = _SECTION_DEFS[key]["title"]
            cell_value = ws.cell(row=title_row, column=_COL_A).value
            assert cell_value is None, (
                f"BUG CONFIRMED: Section {key} title cell (row {title_row}, col A) "
                f"is not None — got {cell_value!r}. "
                f"Unused section title was not cleared by write_layout()."
            )
