"""Fix verification tests for layout-section-dynamic-rendering.

Verifies that after the fix:
- Unused section title cells (col A) are None
- Unused area type cells (col AF) are None
- Rendered sections have non-None title and area type cells

**Validates: Requirements 2.1, 2.2, 2.3, 3.1**
"""
from __future__ import annotations

from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from openpyxl import Workbook

from models.sheets.item_list import ItemEntry, ItemList
from injector.sheet_writers.layout_writer import write_layout, _SECTION_DEFS
from injector.template_loader import WorkbookContext

# Column A = 1
_COL_A = 1
_COL_AF = 32  # column_index_from_string("AF")

_SECTION_KEYS = list(_SECTION_DEFS.keys())  # ["S1", "S2", "S3"]


def _make_workbook_context() -> WorkbookContext:
    """Build a minimal WorkbookContext with placeholder text in all section cells."""
    wb = Workbook()

    layout_ws = wb.active
    layout_ws.title = "画面レイアウト"

    # Pre-fill section title and area type cells with placeholder text
    for key, defn in _SECTION_DEFS.items():
        layout_ws.cell(row=defn["title"], column=_COL_A).value = (
            f"■ {key}: テンプレートプレースホルダー"
        )
        layout_ws.cell(row=defn["area_type"], column=_COL_AF).value = (
            f"■ {key}エリアプレースホルダー"
        )

    item_list_ws = wb.create_sheet("画面項目一覧")
    item_list_ws["Q2"] = "テスト画面"

    return WorkbookContext(
        wb=wb,
        nr_index={},
        template_path=Path("fake_template.xlsx"),
    )


def _make_item_list(n_sections: int) -> ItemList:
    """Build an ItemList with n_sections groups, each with 1 item."""
    section_names = ["検索条件エリア", "一覧グリッドエリア", "編集フォームエリア"]
    entries = [
        ItemEntry(
            section=section_names[i],
            no=i + 1,
            item_name=f"テスト項目{i + 1}",
            component_type="TextInput",
            data_type="String",
        )
        for i in range(n_sections)
    ]
    return ItemList(entries=entries)


def _make_layout():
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
class TestLayoutSectionFix:
    """Fix verification unit tests for dynamic section rendering."""

    def test_single_section_no_empty_s2_s3(self):
        """1 section → S2 and S3 title cells are None."""
        ctx = _make_workbook_context()
        write_layout(ctx, _make_layout(), _make_item_list(1))
        ws = ctx.wb["画面レイアウト"]

        for key in ["S2", "S3"]:
            title_row = _SECTION_DEFS[key]["title"]
            assert ws.cell(row=title_row, column=_COL_A).value is None, (
                f"Section {key} title cell should be None for 1-section screen"
            )

    def test_two_sections_no_empty_s3(self):
        """2 sections → S3 title cell is None."""
        ctx = _make_workbook_context()
        write_layout(ctx, _make_layout(), _make_item_list(2))
        ws = ctx.wb["画面レイアウト"]

        title_row = _SECTION_DEFS["S3"]["title"]
        assert ws.cell(row=title_row, column=_COL_A).value is None, (
            "Section S3 title cell should be None for 2-section screen"
        )

    def test_three_sections_all_rendered(self):
        """3 sections → all 3 title cells non-None."""
        ctx = _make_workbook_context()
        write_layout(ctx, _make_layout(), _make_item_list(3))
        ws = ctx.wb["画面レイアウト"]

        for key in _SECTION_KEYS:
            title_row = _SECTION_DEFS[key]["title"]
            assert ws.cell(row=title_row, column=_COL_A).value is not None, (
                f"Section {key} title cell should be non-None for 3-section screen"
            )

    def test_area_type_written_for_rendered_sections(self):
        """Area type cell starts with '■ ' for rendered sections."""
        ctx = _make_workbook_context()
        write_layout(ctx, _make_layout(), _make_item_list(2))
        ws = ctx.wb["画面レイアウト"]

        for key in ["S1", "S2"]:
            area_type_row = _SECTION_DEFS[key]["area_type"]
            value = ws.cell(row=area_type_row, column=_COL_AF).value
            assert value is not None, (
                f"Section {key} area type cell should not be None"
            )
            assert str(value).startswith("■ "), (
                f"Section {key} area type cell should start with '■ ', got {value!r}"
            )

    def test_area_type_cleared_for_unused_sections(self):
        """Area type cell is None for unused sections."""
        ctx = _make_workbook_context()
        write_layout(ctx, _make_layout(), _make_item_list(1))
        ws = ctx.wb["画面レイアウト"]

        for key in ["S2", "S3"]:
            area_type_row = _SECTION_DEFS[key]["area_type"]
            value = ws.cell(row=area_type_row, column=_COL_AF).value
            assert value is None, (
                f"Section {key} area type cell should be None for 1-section screen, "
                f"got {value!r}"
            )


@pytest.mark.unit
class TestLayoutSectionCountProperty:
    """Property-based tests: P1+P3 — section count matches groups.

    **Validates: Requirements 2.1, 2.2, 3.1**
    """

    @given(st.integers(min_value=1, max_value=3))
    @settings(max_examples=20)
    def test_exactly_n_title_cells_non_none(self, n_sections: int) -> None:
        """P1+P3: For any N in [1,2,3], exactly N title cells are non-None.

        **Validates: Requirements 2.1, 2.2, 3.1**
        """
        ctx = _make_workbook_context()
        write_layout(ctx, _make_layout(), _make_item_list(n_sections))
        ws = ctx.wb["画面レイアウト"]

        non_none_count = 0
        for key in _SECTION_KEYS:
            title_row = _SECTION_DEFS[key]["title"]
            if ws.cell(row=title_row, column=_COL_A).value is not None:
                non_none_count += 1

        assert non_none_count == n_sections, (
            f"Expected exactly {n_sections} non-None title cells, "
            f"got {non_none_count}"
        )

        # Also verify the None cells are the trailing ones (P3)
        for i, key in enumerate(_SECTION_KEYS):
            title_row = _SECTION_DEFS[key]["title"]
            cell_value = ws.cell(row=title_row, column=_COL_A).value
            if i < n_sections:
                assert cell_value is not None, (
                    f"Section {key} (index {i}) should be non-None for {n_sections} sections"
                )
            else:
                assert cell_value is None, (
                    f"Section {key} (index {i}) should be None for {n_sections} sections, "
                    f"got {cell_value!r}"
                )
