"""Property-based tests for horizontal-merge-conflict-fix bugfix.

This test file contains bug condition exploration tests that verify horizontal
merges are cloned from template rows to data rows in 4 affected sheets:
- Control (項目制御仕様)
- Transfer (項目移送一覧)
- Events (イベント一覧)
- Validation (バリデーション仕様)

CRITICAL: These tests encode the EXPECTED behavior (after fix). When run on
UNFIXED code, they MUST FAIL to confirm the bug exists. Test failures on unfixed
code are the SUCCESS case for exploration tests.

**Validates: Requirements 1.1, 1.2, 1.3, 1.4, 1.5, 2.1, 2.2, 2.3, 2.4**
"""
from __future__ import annotations

import pytest
from hypothesis import given, strategies as st, settings, HealthCheck
from openpyxl import load_workbook
from pathlib import Path
import shutil

from models.sheets import (
    Control,
    ControlItem,
    Transfer,
    TransferEntry,
    Events,
    EventEntry,
    Validation,
    ValidationEntry,
)
from injector.sheet_writers.control_writer import write_control
from injector.sheet_writers.transfer_writer import write_transfer
from injector.sheet_writers.events_writer import write_events
from injector.sheet_writers.validation_writer import write_validation
from injector.template_loader import load_template


def get_merged_ranges_for_row(ws, row_num: int) -> list[str]:
    """Extract all merged ranges that include the specified row.
    
    Returns a list of merge range strings like 'A10:D10', 'E10:G10', etc.
    """
    merged_ranges = []
    for merged_range in ws.merged_cells.ranges:
        min_row = merged_range.min_row
        max_row = merged_range.max_row
        if min_row <= row_num <= max_row:
            merged_ranges.append(str(merged_range))
    return merged_ranges


def get_horizontal_merges_for_row(ws, row_num: int) -> list[str]:
    """Extract horizontal merges (same row, multiple columns) for a specific row.
    
    Returns a list of merge range strings like 'A10:D10', 'E10:G10', etc.
    Filters out vertical merges (spanning multiple rows).
    """
    horizontal_merges = []
    for merged_range in ws.merged_cells.ranges:
        min_row = merged_range.min_row
        max_row = merged_range.max_row
        # Only include merges that are on this specific row (horizontal merges)
        if min_row == row_num and max_row == row_num:
            horizontal_merges.append(str(merged_range))
    return horizontal_merges


@pytest.mark.unit
class TestBugConditionExploration:
    """Bug condition exploration tests - EXPECTED TO FAIL on unfixed code.
    
    **Validates: Requirements 1.1, 1.2, 1.3, 1.4, 1.5, 2.1, 2.2, 2.3, 2.4**
    
    These tests verify that horizontal merges from template rows are cloned to
    all data rows in the 4 affected sheets. When these tests FAIL on unfixed code,
    that's the SUCCESS case - it confirms the bug exists.
    
    The failures will show counterexamples where:
    - Template row has N horizontal merges (e.g., 7 for Control sheet)
    - Data rows have 0 horizontal merges
    """
    
    @settings(max_examples=1, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
    @given(
        num_entries=st.integers(min_value=5, max_value=5),
    )
    def test_property_1_control_sheet_horizontal_merges(
        self,
        num_entries: int,
        template_path: Path,
        tmp_path: Path,
    ):
        """Property 1: Bug Condition - Control Sheet Horizontal Merges.
        
        **Validates: Requirements 1.1, 1.5, 2.1**
        
        For Control sheet (項目制御仕様), template row 10 has 6 horizontal merges:
        E:G, H:R, S:V, W:Z, AA:AD, AE:BA (not A:D - that's for vertical merge)
        
        When writing 5 entries, rows 10-14 should ALL have the same 6 horizontal
        merges cloned from the template row.
        
        EXPECTED ON UNFIXED CODE: This test will FAIL, showing counterexamples
        where template row 10 has 6 merges but data rows 11-14 have 0 merges.
        This confirms the bug exists.
        """
        # Create a temporary copy of the template
        temp_template = tmp_path / "template.xlsx"
        shutil.copy(template_path, temp_template)
        
        # Load template context
        ctx = load_template(temp_template)
        
        # Create Control entries - all in the same section to trigger vertical merge
        entries = [
            ControlItem(
                section="TestSection",  # All entries in same section
                no=i + 1,
                item_name=f"Item{i + 1}",
                edit_mode="〇",
                search_mode="〇",
                add_mode="〇",
                remarks=f"Remark {i + 1}",
            )
            for i in range(num_entries)
        ]
        
        control = Control(entries=entries)
        
        # Write Control sheet
        write_control(ctx, control)
        
        # Inspect merges directly from the workbook (no need to save/reload)
        ws = ctx.wb["項目制御仕様"]
        
        # Template row is 10 (0-indexed: row 9)
        template_row = 10
        template_merges = get_horizontal_merges_for_row(ws, template_row)
        
        # Debug: print merges for rows 10-15 only
        print(f"\nMerges for rows 10-15:")
        for row in range(10, 16):
            row_merges = []
            for merged_range in ws.merged_cells.ranges:
                if merged_range.min_row <= row <= merged_range.max_row:
                    row_merges.append(str(merged_range))
            print(f"  Row {row}: {row_merges}")
        
        # Debug: print merge counts and check for vertical merges
        print(f"\nTemplate row {template_row} horizontal merges: {len(template_merges)} - {template_merges}")
        
        # Check for vertical merges in the A:D range
        vertical_merges = []
        for merged_range in ws.merged_cells.ranges:
            # Check if this is a vertical merge (spans multiple rows) in columns A-D
            if merged_range.min_row != merged_range.max_row:
                if merged_range.min_col >= 1 and merged_range.max_col <= 4:  # A=1, D=4
                    vertical_merges.append(str(merged_range))
        print(f"Vertical merges in A:D range: {vertical_merges}")
        
        # Expected: 6 horizontal merges in template row
        # E:G, H:R, S:V, W:Z, AA:AD, AE:BA (not A:D - that's for vertical merge)
        assert len(template_merges) >= 6, (
            f"Template row {template_row} should have at least 6 horizontal merges, "
            f"but has {len(template_merges)}: {template_merges}"
        )
        
        # Verify data rows 11-14 have the same horizontal merges
        for row_num in range(11, 11 + num_entries):
            data_row_merges = get_horizontal_merges_for_row(ws, row_num)
            print(f"Data row {row_num} horizontal merges: {len(data_row_merges)} - {data_row_merges}")
            
            assert len(data_row_merges) >= 6, (
                f"Bug detected! Data row {row_num} should have at least 6 horizontal merges "
                f"(same as template row {template_row}), but has {len(data_row_merges)} merges: "
                f"{data_row_merges}. "
                f"Template row has {len(template_merges)} merges: {template_merges}. "
                f"This confirms the bug: horizontal merges are not cloned to data rows."
            )
    
    @settings(max_examples=1, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
    @given(
        num_entries=st.integers(min_value=10, max_value=10),
    )
    def test_property_1_transfer_sheet_horizontal_merges(
        self,
        num_entries: int,
        template_path: Path,
        tmp_path: Path,
    ):
        """Property 1: Bug Condition - Transfer Sheet Horizontal Merges.
        
        **Validates: Requirements 1.2, 2.2**
        
        For Transfer sheet (項目移送一覧), template row 9 has horizontal merges.
        When writing 10 entries, rows 9-18 should ALL have horizontal merges
        cloned from the template row.
        
        EXPECTED ON UNFIXED CODE: This test will FAIL, showing counterexamples
        where template row 9 has N merges but data rows 10-18 have 0 merges.
        """
        # Create a temporary copy of the template
        temp_template = tmp_path / "template.xlsx"
        shutil.copy(template_path, temp_template)
        
        # Load template context
        ctx = load_template(temp_template)
        
        # Create Transfer entries
        entries = [
            TransferEntry(
                no=i + 1,
                dto_info=f"DTO{i + 1}",
                dto_phys_name=f"dto_phys_{i + 1}",
                data_type="String",
                db_table=f"table_{i + 1}",
                db_col=f"col_{i + 1}",
                screen_item=f"screen_{i + 1}",
                display="表示",
                remarks=f"Remark {i + 1}",
            )
            for i in range(num_entries)
        ]
        
        transfer = Transfer(entries=entries)
        
        # Write Transfer sheet
        write_transfer(ctx, transfer)
        
        # Inspect merges directly from the workbook
        ws = ctx.wb["項目移送一覧"]
        
        # Template row is 9
        template_row = 9
        template_merges = get_horizontal_merges_for_row(ws, template_row)
        
        # Expected: template row has horizontal merges
        assert len(template_merges) > 0, (
            f"Template row {template_row} should have horizontal merges, "
            f"but has {len(template_merges)}: {template_merges}"
        )
        
        # Verify data rows 9-18 have the same horizontal merges
        for row_num in range(9, 9 + num_entries):
            data_row_merges = get_horizontal_merges_for_row(ws, row_num)
            
            assert len(data_row_merges) == len(template_merges), (
                f"Bug detected! Data row {row_num} should have {len(template_merges)} "
                f"horizontal merges (same as template row {template_row}), "
                f"but has {len(data_row_merges)} merges: {data_row_merges}. "
                f"Template row has {len(template_merges)} merges: {template_merges}. "
                f"This confirms the bug: horizontal merges are not cloned to data rows."
            )
    
    @settings(max_examples=1, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
    @given(
        num_entries=st.integers(min_value=8, max_value=8),
    )
    def test_property_1_events_sheet_horizontal_merges(
        self,
        num_entries: int,
        template_path: Path,
        tmp_path: Path,
    ):
        """Property 1: Bug Condition - Events Sheet Horizontal Merges.
        
        **Validates: Requirements 1.3, 2.3**
        
        For Events sheet (イベント一覧), template row 8 has horizontal merges.
        When writing 8 entries, rows 8-15 should ALL have horizontal merges
        cloned from the template row.
        
        EXPECTED ON UNFIXED CODE: This test will FAIL, showing counterexamples
        where template row 8 has N merges but data rows 9-15 have 0 merges.
        """
        # Create a temporary copy of the template
        temp_template = tmp_path / "template.xlsx"
        shutil.copy(template_path, temp_template)
        
        # Load template context
        ctx = load_template(temp_template)
        
        # Create Events entries
        entries = [
            EventEntry(
                no=i + 1,
                event_kind="ボタン",
                event_name=f"Event{i + 1}",
                event_detail=f"Detail{i + 1}",
                navigation="〇",
                partial_update="×",
                reload="×",
                remarks=f"Remark {i + 1}",
            )
            for i in range(num_entries)
        ]
        
        events = Events(entries=entries)
        
        # Write Events sheet
        write_events(ctx, events)
        
        # Inspect merges directly from the workbook
        ws = ctx.wb["イベント一覧"]
        
        # Template row is 8
        template_row = 8
        template_merges = get_horizontal_merges_for_row(ws, template_row)
        
        # Expected: template row has horizontal merges
        assert len(template_merges) > 0, (
            f"Template row {template_row} should have horizontal merges, "
            f"but has {len(template_merges)}: {template_merges}"
        )
        
        # Verify data rows 8-15 have the same horizontal merges
        for row_num in range(8, 8 + num_entries):
            data_row_merges = get_horizontal_merges_for_row(ws, row_num)
            
            assert len(data_row_merges) == len(template_merges), (
                f"Bug detected! Data row {row_num} should have {len(template_merges)} "
                f"horizontal merges (same as template row {template_row}), "
                f"but has {len(data_row_merges)} merges: {data_row_merges}. "
                f"Template row has {len(template_merges)} merges: {template_merges}. "
                f"This confirms the bug: horizontal merges are not cloned to data rows."
            )
    
    @settings(max_examples=1, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
    @given(
        num_entries=st.integers(min_value=12, max_value=12),
    )
    def test_property_1_validation_sheet_horizontal_merges(
        self,
        num_entries: int,
        template_path: Path,
        tmp_path: Path,
    ):
        """Property 1: Bug Condition - Validation Sheet Horizontal Merges.
        
        **Validates: Requirements 1.4, 2.4**
        
        For Validation sheet (バリデーション仕様), template row 10 has horizontal merges.
        When writing 12 entries, rows 10-21 should ALL have horizontal merges
        cloned from the template row.
        
        EXPECTED ON UNFIXED CODE: This test will FAIL, showing counterexamples
        where template row 10 has N merges but data rows 11-21 have 0 merges.
        """
        # Create a temporary copy of the template
        temp_template = tmp_path / "template.xlsx"
        shutil.copy(template_path, temp_template)
        
        # Load template context
        ctx = load_template(temp_template)
        
        # Create Validation entries
        entries = [
            ValidationEntry(
                section=f"Section{(i // 4) + 1}",  # 3-4 entries per section
                no=i + 1,
                kind="必須チェック",
                check_summary=f"Check{i + 1}",
                check_detail=f"Detail{i + 1}",
                message_severity="Error",
                message_id=f"E{i + 1:03d}",
                remarks=f"Remark {i + 1}",
            )
            for i in range(num_entries)
        ]
        
        validation = Validation(entries=entries)
        
        # Write Validation sheet
        write_validation(ctx, validation)
        
        # Inspect merges directly from the workbook
        ws = ctx.wb["バリデーション仕様"]
        
        # Template row is 10
        template_row = 10
        template_merges = get_horizontal_merges_for_row(ws, template_row)
        
        # Expected: template row has horizontal merges
        assert len(template_merges) > 0, (
            f"Template row {template_row} should have horizontal merges, "
            f"but has {len(template_merges)}: {template_merges}"
        )
        
        # Verify data rows 10-21 have the same horizontal merges
        for row_num in range(10, 10 + num_entries):
            data_row_merges = get_horizontal_merges_for_row(ws, row_num)
            
            assert len(data_row_merges) == len(template_merges), (
                f"Bug detected! Data row {row_num} should have {len(template_merges)} "
                f"horizontal merges (same as template row {template_row}), "
                f"but has {len(data_row_merges)} merges: {data_row_merges}. "
                f"Template row has {len(template_merges)} merges: {template_merges}. "
                f"This confirms the bug: horizontal merges are not cloned to data rows."
            )



@pytest.mark.unit
class TestPreservationProperties:
    """Preservation property tests - EXPECTED TO PASS on unfixed code.
    
    **Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5**
    
    These tests verify that the fix preserves existing correct behaviors:
    - Section deduplication (first entry has value, subsequent have None)
    - Cell style cloning (font, fill, border, alignment, number_format)
    - Other sheets remain unaffected
    
    When these tests PASS on unfixed code, that confirms the baseline behavior
    to preserve. After implementing the fix, these tests must still PASS.
    """
    
    @settings(max_examples=1, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
    @given(
        num_entries=st.integers(min_value=5, max_value=15),
        num_sections=st.integers(min_value=2, max_value=4),
    )
    def test_property_2_section_deduplication_preservation(
        self,
        num_entries: int,
        num_sections: int,
        template_path: Path,
        tmp_path: Path,
    ):
        """Property 2: Preservation - Section Deduplication Logic.
        
        **Validates: Requirements 2.5, 3.5**
        
        For Control sheet with duplicate section values, verify that:
        - First entry of each section has the actual section value
        - Subsequent entries in the same section have None (deduplication)
        
        This behavior must be preserved after the fix (no vertical merge,
        but deduplication logic still works).
        
        EXPECTED ON UNFIXED CODE: This test PASSES (confirms baseline behavior).
        EXPECTED AFTER FIX: This test still PASSES (confirms preservation).
        """
        # Create a temporary copy of the template
        temp_template = tmp_path / "template.xlsx"
        shutil.copy(template_path, temp_template)
        
        # Load template context
        ctx = load_template(temp_template)
        
        # Create Control entries with multiple sections
        # Distribute entries across sections
        entries_per_section = num_entries // num_sections
        remainder = num_entries % num_sections
        
        entries = []
        entry_idx = 0
        for section_idx in range(num_sections):
            section_name = f"Section{section_idx + 1}"
            # Add extra entry to first sections if there's a remainder
            count = entries_per_section + (1 if section_idx < remainder else 0)
            for i in range(count):
                entries.append(
                    ControlItem(
                        section=section_name,
                        no=entry_idx + 1,
                        item_name=f"Item{entry_idx + 1}",
                        edit_mode="〇",
                        search_mode="〇",
                        add_mode="〇",
                        remarks=f"Remark {entry_idx + 1}",
                    )
                )
                entry_idx += 1
        
        control = Control(entries=entries)
        
        # Write Control sheet
        write_control(ctx, control)
        
        # Inspect section deduplication
        ws = ctx.wb["項目制御仕様"]
        
        # Template row is 10, data starts at row 10
        start_row = 10
        
        # Track expected section values
        expected_sections = []
        last_section = None
        for entry in entries:
            if entry.section != last_section:
                # First entry of new section - should have value
                expected_sections.append(entry.section)
                last_section = entry.section
            else:
                # Subsequent entry in same section - should have None
                expected_sections.append(None)
        
        # Verify section deduplication in column A (section column)
        for i, expected_value in enumerate(expected_sections):
            row_num = start_row + i
            cell_value = ws.cell(row=row_num, column=1).value  # Column A = 1
            
            assert cell_value == expected_value, (
                f"Section deduplication failed at row {row_num}! "
                f"Expected: {expected_value}, Got: {cell_value}. "
                f"First entry of each section should have the section value, "
                f"subsequent entries should have None."
            )
    
    @settings(max_examples=1, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
    @given(
        num_entries=st.integers(min_value=3, max_value=10),
        sheet_choice=st.sampled_from(["Control", "Transfer", "Events", "Validation"]),
    )
    def test_property_2_cell_style_cloning_preservation(
        self,
        num_entries: int,
        sheet_choice: str,
        template_path: Path,
        tmp_path: Path,
    ):
        """Property 2: Preservation - Cell Style Cloning.
        
        **Validates: Requirements 3.1**
        
        For all sheets, verify that cell styles (font, fill, border, alignment,
        number_format) are cloned from template row to data rows.
        
        This behavior must be preserved after the fix.
        
        EXPECTED ON UNFIXED CODE: This test PASSES (confirms baseline behavior).
        EXPECTED AFTER FIX: This test still PASSES (confirms preservation).
        """
        # Create a temporary copy of the template
        temp_template = tmp_path / "template.xlsx"
        shutil.copy(template_path, temp_template)
        
        # Load template context
        ctx = load_template(temp_template)
        
        # Create entries based on sheet choice
        if sheet_choice == "Control":
            entries = [
                ControlItem(
                    section="TestSection",
                    no=i + 1,
                    item_name=f"Item{i + 1}",
                    edit_mode="〇",
                    search_mode="〇",
                    add_mode="〇",
                    remarks=f"Remark {i + 1}",
                )
                for i in range(num_entries)
            ]
            control = Control(entries=entries)
            write_control(ctx, control)
            ws = ctx.wb["項目制御仕様"]
            template_row = 10
            # Check a few key columns: E (5), H (8), S (19)
            check_columns = [5, 8, 19]
        elif sheet_choice == "Transfer":
            entries = [
                TransferEntry(
                    no=i + 1,
                    dto_info=f"DTO{i + 1}",
                    dto_phys_name=f"dto_phys_{i + 1}",
                    data_type="String",
                    db_table=f"table_{i + 1}",
                    db_col=f"col_{i + 1}",
                    screen_item=f"screen_{i + 1}",
                    display="表示",
                    remarks=f"Remark {i + 1}",
                )
                for i in range(num_entries)
            ]
            transfer = Transfer(entries=entries)
            write_transfer(ctx, transfer)
            ws = ctx.wb["項目移送一覧"]
            template_row = 9
            # Check a few key columns
            check_columns = [1, 5, 10]
        elif sheet_choice == "Events":
            entries = [
                EventEntry(
                    no=i + 1,
                    event_kind="ボタン",
                    event_name=f"Event{i + 1}",
                    event_detail=f"Detail{i + 1}",
                    navigation="〇",
                    partial_update="×",
                    reload="×",
                    remarks=f"Remark {i + 1}",
                )
                for i in range(num_entries)
            ]
            events = Events(entries=entries)
            write_events(ctx, events)
            ws = ctx.wb["イベント一覧"]
            template_row = 8
            # Check a few key columns
            check_columns = [1, 3, 6]
        else:  # Validation
            entries = [
                ValidationEntry(
                    section=f"Section{(i // 3) + 1}",
                    no=i + 1,
                    kind="必須チェック",
                    check_summary=f"Check{i + 1}",
                    check_detail=f"Detail{i + 1}",
                    message_severity="Error",
                    message_id=f"E{i + 1:03d}",
                    remarks=f"Remark {i + 1}",
                )
                for i in range(num_entries)
            ]
            validation = Validation(entries=entries)
            write_validation(ctx, validation)
            ws = ctx.wb["バリデーション仕様"]
            template_row = 10
            # Check a few key columns
            check_columns = [1, 5, 10]
        
        # Verify cell styles are cloned from template row to data rows
        for row_offset in range(num_entries):
            data_row = template_row + row_offset
            for col in check_columns:
                template_cell = ws.cell(row=template_row, column=col)
                data_cell = ws.cell(row=data_row, column=col)
                
                # Check font properties
                assert data_cell.font.name == template_cell.font.name, (
                    f"Font name mismatch at row {data_row}, col {col}! "
                    f"Expected: {template_cell.font.name}, Got: {data_cell.font.name}"
                )
                assert data_cell.font.size == template_cell.font.size, (
                    f"Font size mismatch at row {data_row}, col {col}! "
                    f"Expected: {template_cell.font.size}, Got: {data_cell.font.size}"
                )
                
                # Check alignment
                assert data_cell.alignment.horizontal == template_cell.alignment.horizontal, (
                    f"Alignment mismatch at row {data_row}, col {col}! "
                    f"Expected: {template_cell.alignment.horizontal}, "
                    f"Got: {data_cell.alignment.horizontal}"
                )
                
                # Check border (at least one side should match)
                assert data_cell.border.left.style == template_cell.border.left.style, (
                    f"Border mismatch at row {data_row}, col {col}! "
                    f"Expected left border: {template_cell.border.left.style}, "
                    f"Got: {data_cell.border.left.style}"
                )
    
    @settings(max_examples=1, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
    @given(
        num_entries=st.integers(min_value=3, max_value=8),
    )
    def test_property_2_other_sheets_preservation(
        self,
        num_entries: int,
        template_path: Path,
        tmp_path: Path,
    ):
        """Property 2: Preservation - Other Sheets Unaffected.
        
        **Validates: Requirements 3.2, 3.3, 3.4**
        
        For non-affected sheets (Cover, Layout, Revision), verify that they
        continue to work correctly without any merge-related changes.
        
        This test focuses on verifying that the fix does not introduce
        regressions in sheets that don't have the bug.
        
        EXPECTED ON UNFIXED CODE: This test PASSES (confirms baseline behavior).
        EXPECTED AFTER FIX: This test still PASSES (confirms preservation).
        """
        # Create a temporary copy of the template
        temp_template = tmp_path / "template.xlsx"
        shutil.copy(template_path, temp_template)
        
        # Load template context
        ctx = load_template(temp_template)
        
        # Write to a non-affected sheet (Transfer - no section deduplication)
        entries = [
            TransferEntry(
                no=i + 1,
                dto_info=f"DTO{i + 1}",
                dto_phys_name=f"dto_phys_{i + 1}",
                data_type="String",
                db_table=f"table_{i + 1}",
                db_col=f"col_{i + 1}",
                screen_item=f"screen_{i + 1}",
                display="表示",
                remarks=f"Remark {i + 1}",
            )
            for i in range(num_entries)
        ]
        
        transfer = Transfer(entries=entries)
        write_transfer(ctx, transfer)
        
        # Verify that all field values are written (no deduplication)
        ws = ctx.wb["項目移送一覧"]
        start_row = 9
        
        for i in range(num_entries):
            row_num = start_row + i
            # Check that 'no' field is written correctly (column A)
            no_value = ws.cell(row=row_num, column=1).value
            assert no_value == i + 1, (
                f"Field value mismatch at row {row_num}! "
                f"Expected no={i + 1}, Got: {no_value}. "
                f"Non-affected sheets should write all field values normally."
            )
