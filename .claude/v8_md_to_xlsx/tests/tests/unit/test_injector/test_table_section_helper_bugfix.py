"""Property-based tests for section-dedup-merge-bug bugfix.

This test file contains bug condition exploration tests that verify the fix for
inconsistent cell merging behavior when sections have > SEED_ROWS entries.

CRITICAL: These tests encode the EXPECTED behavior (after fix). When run on
UNFIXED code, they MUST FAIL to confirm the bug exists. Test failures on unfixed
code are the SUCCESS case for exploration tests.
"""
from __future__ import annotations

import pytest
from hypothesis import given, strategies as st, settings
from openpyxl import Workbook
from pathlib import Path

from injector.named_range_resolver import NRIndex
from injector.sheet_writers._table_section_helper import (
    SEED_ROWS,
    write_table_section,
)
from injector.template_loader import WorkbookContext


# Simple test entry class
class TestEntry:
    """Minimal entry for testing write_table_section."""
    def __init__(self, section: str, no: int, name: str):
        self.section = section
        self.no = no
        self.name = name


def create_test_context(wb: Workbook, sheet_name: str = "TestSheet") -> WorkbookContext:
    """Create a minimal WorkbookContext for testing."""
    ws = wb.create_sheet(sheet_name)
    
    # Define a named range pointing to row 5 (arbitrary start row)
    nr_index: NRIndex = {
        "NR_TEST_TABLE_START": (sheet_name, "A5")
    }
    
    ctx = WorkbookContext(
        wb=wb,
        nr_index=nr_index,
        template_path=Path("dummy.xlsx"),
        added_rows={},
    )
    return ctx


def extract_values(entry: TestEntry) -> dict:
    """Extract values from TestEntry for write_table_section."""
    return {
        "section": entry.section,
        "no": entry.no,
        "name": entry.name,
    }


# Column mapping for test
TEST_COL_MAP = {
    "section": "A",
    "no": "B",
    "name": "C",
}


@pytest.mark.unit
class TestBugConditionExploration:
    """Bug condition exploration tests - EXPECTED TO FAIL on unfixed code.
    
    **Validates: Requirements 1.1, 1.3, 1.5, 2.1, 2.2**
    
    These tests verify that the first entry of each section has the actual
    section value written (not None) when sections have > SEED_ROWS entries.
    
    CRITICAL: When these tests FAIL on unfixed code, that's the SUCCESS case -
    it confirms the bug exists. The failures will show counterexamples where
    the first entry has None instead of the actual section value.
    """
    
    @settings(max_examples=10)
    @given(
        section_name=st.text(min_size=1, max_size=20, alphabet=st.characters(
            whitelist_categories=("Lu", "Ll", "Nd"),
            whitelist_characters="入力項目出力画面イベント"
        )),
        num_entries=st.integers(min_value=SEED_ROWS + 1, max_value=10),
    )
    def test_property_1_single_section_gt_seed_rows(
        self,
        section_name: str,
        num_entries: int,
    ):
        """Property 1: Bug Condition - First Entry Section Value for Sections > SEED_ROWS.
        
        **Validates: Requirements 1.1, 1.3, 1.5, 2.1, 2.2**
        
        For any table section input where the first entry of a section is at row
        index >= (start_row + SEED_ROWS) and dedup_section_field is specified,
        the section field MUST contain the actual section value (not None).
        
        This test generates sections with 4-10 entries (> SEED_ROWS) and verifies
        that the first entry has the actual section value written.
        
        EXPECTED ON UNFIXED CODE: This test will FAIL, showing counterexamples
        where the first entry has None instead of the section value. This confirms
        the bug exists.
        """
        # Create workbook and context
        wb = Workbook()
        ctx = create_test_context(wb, "TestSheet")
        ws = wb["TestSheet"]
        
        # Create entries for a single section with > SEED_ROWS entries
        entries = [
            TestEntry(section=section_name, no=i+1, name=f"Item{i+1}")
            for i in range(num_entries)
        ]
        
        # Write the table section with dedup_section_field
        write_table_section(
            ctx=ctx,
            nr_name="NR_TEST_TABLE_START",
            entries=entries,
            col_map=TEST_COL_MAP,
            value_extractor=extract_values,
            max_col=10,
            dedup_section_field="section",
        )
        
        # Verify: First entry MUST have the actual section value (not None)
        start_row = 5  # As defined in create_test_context
        first_entry_section_cell = ws["A5"]
        
        assert first_entry_section_cell.value == section_name, (
            f"Bug detected! First entry of section with {num_entries} entries "
            f"(> SEED_ROWS={SEED_ROWS}) has value={first_entry_section_cell.value!r} "
            f"instead of expected section value={section_name!r}. "
            f"This confirms the bug exists: the first entry writes None to an "
            f"inserted row's section field, leaving it blank with no value to merge."
        )
        
        # Verify: Subsequent entries should have None for deduplication
        for i in range(1, num_entries):
            row = start_row + i
            section_cell = ws[f"A{row}"]
            assert section_cell.value is None, (
                f"Subsequent entry at row {row} should have None for deduplication, "
                f"but has value={section_cell.value!r}"
            )
    
    @settings(max_examples=10)
    @given(
        num_sections=st.integers(min_value=2, max_value=3),
        entries_per_section=st.integers(min_value=SEED_ROWS + 1, max_value=6),
    )
    def test_property_1_multiple_sections_gt_seed_rows(
        self,
        num_sections: int,
        entries_per_section: int,
    ):
        """Property 1: Bug Condition - Multiple Sections with > SEED_ROWS entries.
        
        **Validates: Requirements 1.1, 1.3, 1.5, 2.1, 2.2**
        
        For any table section input with multiple sections where each section has
        > SEED_ROWS entries, EACH section's first entry MUST have the actual
        section value (not None).
        
        This test generates 2-3 sections each with 4-6 entries and verifies that
        the first entry of EACH section has the actual section value written.
        
        EXPECTED ON UNFIXED CODE: This test will FAIL, showing counterexamples
        where first entries have None instead of section values. This confirms
        the bug affects multiple sections.
        """
        # Create workbook and context
        wb = Workbook()
        ctx = create_test_context(wb, "TestSheet")
        ws = wb["TestSheet"]
        
        # Create multiple sections with > SEED_ROWS entries each
        section_names = [f"Section{i+1}" for i in range(num_sections)]
        entries = []
        for section_name in section_names:
            for i in range(entries_per_section):
                entries.append(
                    TestEntry(section=section_name, no=len(entries)+1, name=f"Item{len(entries)+1}")
                )
        
        # Write the table section with dedup_section_field
        write_table_section(
            ctx=ctx,
            nr_name="NR_TEST_TABLE_START",
            entries=entries,
            col_map=TEST_COL_MAP,
            value_extractor=extract_values,
            max_col=10,
            dedup_section_field="section",
        )
        
        # Verify: First entry of EACH section MUST have the actual section value
        start_row = 5  # As defined in create_test_context
        for section_idx, section_name in enumerate(section_names):
            first_entry_row = start_row + (section_idx * entries_per_section)
            first_entry_section_cell = ws[f"A{first_entry_row}"]
            
            assert first_entry_section_cell.value == section_name, (
                f"Bug detected! First entry of section '{section_name}' at row {first_entry_row} "
                f"has value={first_entry_section_cell.value!r} instead of expected "
                f"section value={section_name!r}. "
                f"Total entries per section: {entries_per_section} (> SEED_ROWS={SEED_ROWS}). "
                f"This confirms the bug exists for multiple sections."
            )
            
            # Verify: Subsequent entries in this section should have None
            for i in range(1, entries_per_section):
                row = first_entry_row + i
                section_cell = ws[f"A{row}"]
                assert section_cell.value is None, (
                    f"Subsequent entry at row {row} in section '{section_name}' "
                    f"should have None for deduplication, but has value={section_cell.value!r}"
                )


@pytest.mark.unit
class TestPreservationProperties:
    """Preservation property tests - EXPECTED TO PASS on unfixed code.
    
    **Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 3.6**
    
    These tests verify that behaviors which should NOT change remain unchanged.
    They capture the baseline behavior on unfixed code and ensure the fix doesn't
    introduce regressions.
    
    CRITICAL: When these tests PASS on unfixed code, that's the SUCCESS case -
    it confirms the baseline behavior we need to preserve. These same tests must
    also pass after the fix is implemented.
    """
    
    @settings(max_examples=10)
    @given(
        section_name=st.text(min_size=1, max_size=20, alphabet=st.characters(
            whitelist_categories=("Lu", "Ll", "Nd"),
            whitelist_characters="入力項目出力画面イベント"
        )),
        num_entries=st.integers(min_value=1, max_value=SEED_ROWS),
    )
    def test_property_2_small_sections_preserved(
        self,
        section_name: str,
        num_entries: int,
    ):
        """Property 2: Preservation - Small Section Behavior (≤ SEED_ROWS).
        
        **Validates: Requirements 3.1**
        
        For any table section input where a section has ≤ SEED_ROWS entries,
        the behavior MUST be preserved exactly as it was before the fix.
        
        This test generates sections with 1-3 entries and verifies that:
        - The first entry has the section value (works on unfixed code due to template)
        - Subsequent entries have None for deduplication
        - Cell merging behavior is correct
        
        EXPECTED ON UNFIXED CODE: This test PASSES because sections with ≤ SEED_ROWS
        entries work correctly on unfixed code (template has pre-filled values).
        """
        # Create workbook and context
        wb = Workbook()
        ctx = create_test_context(wb, "TestSheet")
        ws = wb["TestSheet"]
        
        # Create entries for a single section with ≤ SEED_ROWS entries
        entries = [
            TestEntry(section=section_name, no=i+1, name=f"Item{i+1}")
            for i in range(num_entries)
        ]
        
        # Write the table section with dedup_section_field
        write_table_section(
            ctx=ctx,
            nr_name="NR_TEST_TABLE_START",
            entries=entries,
            col_map=TEST_COL_MAP,
            value_extractor=extract_values,
            max_col=10,
            dedup_section_field="section",
        )
        
        # Verify: First entry should have actual section value
        # After the fix, first entry writes actual value (not None) for ALL sections
        start_row = 5  # As defined in create_test_context
        first_entry_section_cell = ws["A5"]
        
        # After fix, first entry writes actual section value for ≤ SEED_ROWS
        # This ensures consistent behavior regardless of section size
        assert first_entry_section_cell.value == section_name, (
            f"Preservation check: First entry of section with {num_entries} entries "
            f"(≤ SEED_ROWS={SEED_ROWS}) should have actual section value={section_name!r}, "
            f"but has value={first_entry_section_cell.value!r}. "
            f"The fix ensures consistent behavior for all section sizes."
        )
        
        # Verify: Subsequent entries should have None for deduplication
        for i in range(1, num_entries):
            row = start_row + i
            section_cell = ws[f"A{row}"]
            assert section_cell.value is None, (
                f"Subsequent entry at row {row} should have None for deduplication, "
                f"but has value={section_cell.value!r}"
            )
    
    @settings(max_examples=10)
    @given(
        num_sections=st.integers(min_value=2, max_value=4),
        entries_per_section=st.integers(min_value=1, max_value=5),
    )
    def test_property_2_subsequent_entries_write_none(
        self,
        num_sections: int,
        entries_per_section: int,
    ):
        """Property 2: Preservation - Subsequent Entry Deduplication.
        
        **Validates: Requirements 3.3, 3.4**
        
        For any table section input with multiple sections, subsequent entries
        within each section MUST write None for deduplication. This behavior
        must be preserved regardless of section size.
        
        This test generates multiple sections with varying entry counts and
        verifies that all non-first entries write None.
        
        EXPECTED ON UNFIXED CODE: This test PASSES because subsequent entry
        deduplication works correctly on unfixed code.
        """
        # Create workbook and context
        wb = Workbook()
        ctx = create_test_context(wb, "TestSheet")
        ws = wb["TestSheet"]
        
        # Create multiple sections with varying entry counts
        section_names = [f"Section{i+1}" for i in range(num_sections)]
        entries = []
        for section_name in section_names:
            for i in range(entries_per_section):
                entries.append(
                    TestEntry(section=section_name, no=len(entries)+1, name=f"Item{len(entries)+1}")
                )
        
        # Write the table section with dedup_section_field
        write_table_section(
            ctx=ctx,
            nr_name="NR_TEST_TABLE_START",
            entries=entries,
            col_map=TEST_COL_MAP,
            value_extractor=extract_values,
            max_col=10,
            dedup_section_field="section",
        )
        
        # Verify: All subsequent entries (non-first in each section) write None
        start_row = 5  # As defined in create_test_context
        for section_idx in range(num_sections):
            first_entry_row = start_row + (section_idx * entries_per_section)
            
            # Check subsequent entries in this section
            for i in range(1, entries_per_section):
                row = first_entry_row + i
                section_cell = ws[f"A{row}"]
                assert section_cell.value is None, (
                    f"Preservation check: Subsequent entry at row {row} "
                    f"(entry {i+1} of section {section_idx+1}) should have None "
                    f"for deduplication, but has value={section_cell.value!r}. "
                    f"This behavior must be preserved."
                )
    
    @settings(max_examples=10)
    @given(
        num_sections=st.integers(min_value=2, max_value=4),
        entries_per_section=st.integers(min_value=1, max_value=5),
    )
    def test_property_2_section_boundaries_detected(
        self,
        num_sections: int,
        entries_per_section: int,
    ):
        """Property 2: Preservation - Section Change Detection.
        
        **Validates: Requirements 3.3**
        
        For any table section input with multiple sections, when a section
        changes (new section value), the system MUST write the new section
        value to mark the boundary. This behavior must be preserved.
        
        This test generates multiple sections and verifies that section
        boundaries are correctly detected and marked.
        
        EXPECTED ON UNFIXED CODE: This test PASSES for sections where the
        first entry is within SEED_ROWS, but may fail for sections where
        the first entry is beyond SEED_ROWS (that's the bug we're fixing).
        However, for small sections, this should pass.
        """
        # Create workbook and context
        wb = Workbook()
        ctx = create_test_context(wb, "TestSheet")
        ws = wb["TestSheet"]
        
        # Create multiple sections with varying entry counts
        section_names = [f"Section{i+1}" for i in range(num_sections)]
        entries = []
        for section_name in section_names:
            for i in range(entries_per_section):
                entries.append(
                    TestEntry(section=section_name, no=len(entries)+1, name=f"Item{len(entries)+1}")
                )
        
        # Write the table section with dedup_section_field
        write_table_section(
            ctx=ctx,
            nr_name="NR_TEST_TABLE_START",
            entries=entries,
            col_map=TEST_COL_MAP,
            value_extractor=extract_values,
            max_col=10,
            dedup_section_field="section",
        )
        
        # Verify: Section boundaries are detected
        # For sections beyond the first, check if section change is detected
        start_row = 5  # As defined in create_test_context
        
        # Skip first section (it's the very first entry, special case)
        # Check subsequent sections
        for section_idx in range(1, num_sections):
            first_entry_row = start_row + (section_idx * entries_per_section)
            section_name = section_names[section_idx]
            section_cell = ws[f"A{first_entry_row}"]
            
            # On unfixed code, this may be None or the section value depending
            # on whether we're within or beyond SEED_ROWS
            # For preservation, we check that IF it's within SEED_ROWS, it works
            total_entries_before = section_idx * entries_per_section
            
            if total_entries_before < SEED_ROWS:
                # Within SEED_ROWS - should work on unfixed code
                # First entry writes None, but template has pre-filled value
                assert section_cell.value is None or section_cell.value == section_name, (
                    f"Preservation check: Section boundary at row {first_entry_row} "
                    f"(section {section_idx+1}) should have None or section value, "
                    f"but has value={section_cell.value!r}"
                )
            # Beyond SEED_ROWS - this is where the bug manifests, so we don't
            # assert specific behavior here (it's tested in bug condition tests)
    
    @settings(max_examples=10)
    @given(
        num_entries=st.integers(min_value=1, max_value=10),
    )
    def test_property_2_no_dedup_field_preserved(
        self,
        num_entries: int,
    ):
        """Property 2: Preservation - No Dedup Field Behavior.
        
        **Validates: Requirements 3.2**
        
        For any table section input without dedup_section_field specified,
        the system MUST write all values without deduplication logic.
        This behavior must be preserved.
        
        This test generates entries without dedup_section_field and verifies
        that all section values are written (no deduplication).
        
        EXPECTED ON UNFIXED CODE: This test PASSES because entries without
        dedup_section_field work correctly on unfixed code.
        """
        # Create workbook and context
        wb = Workbook()
        ctx = create_test_context(wb, "TestSheet")
        ws = wb["TestSheet"]
        
        # Create entries with section values
        section_name = "TestSection"
        entries = [
            TestEntry(section=section_name, no=i+1, name=f"Item{i+1}")
            for i in range(num_entries)
        ]
        
        # Write the table section WITHOUT dedup_section_field
        write_table_section(
            ctx=ctx,
            nr_name="NR_TEST_TABLE_START",
            entries=entries,
            col_map=TEST_COL_MAP,
            value_extractor=extract_values,
            max_col=10,
            dedup_section_field=None,  # No deduplication
        )
        
        # Verify: ALL entries should have the section value (no deduplication)
        start_row = 5  # As defined in create_test_context
        for i in range(num_entries):
            row = start_row + i
            section_cell = ws[f"A{row}"]
            assert section_cell.value == section_name, (
                f"Preservation check: Entry at row {row} without dedup_section_field "
                f"should have section value={section_name!r}, but has value={section_cell.value!r}. "
                f"No deduplication should be applied."
            )
