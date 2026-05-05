# Implementation Plan

- [x] 1. Write bug condition exploration test
  - **Property 1: Bug Condition** - Horizontal Merges Missing in Data Rows
  - **CRITICAL**: This test MUST FAIL on unfixed code - failure confirms the bug exists
  - **DO NOT attempt to fix the test or the code when it fails**
  - **NOTE**: This test encodes the expected behavior - it will validate the fix when it passes after implementation
  - **GOAL**: Surface counterexamples that demonstrate the bug exists
  - **Scoped PBT Approach**: For each affected sheet (Control, Transfer, Events, Validation), scope the property to concrete failing cases with multiple entries
  - Test that horizontal merges from template row are cloned to all data rows (from Bug Condition in design)
  - For Control sheet: template row 10 has 7 horizontal merges (A:D, E:G, H:R, S:V, W:Z, AA:AD, AE:BE), verify rows 11-14 have same merges when writing 5 entries
  - For Transfer sheet: template row 9 has horizontal merges, verify rows 10-18 have same merges when writing 10 entries
  - For Events sheet: template row 8 has horizontal merges, verify rows 9-15 have same merges when writing 8 entries
  - For Validation sheet: template row 10 has horizontal merges, verify rows 11-21 have same merges when writing 12 entries
  - Run test on UNFIXED code
  - **EXPECTED OUTCOME**: Test FAILS (this is correct - it proves the bug exists)
  - Document counterexamples found: template row has N merges, data rows have 0 merges
  - Mark task complete when test is written, run, and failure is documented
  - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5_

- [x] 2. Write preservation property tests (BEFORE implementing fix)
  - **Property 2: Preservation** - Section Deduplication and Cell Style Cloning
  - **IMPORTANT**: Follow observation-first methodology
  - Observe behavior on UNFIXED code for non-buggy inputs
  - Observe: Control sheet writes actual section value for first entry, None for subsequent entries (section deduplication)
  - Observe: Cell styles (font, fill, border, alignment, number_format) are cloned from template row to data rows
  - Observe: Other sheets (Cover, Layout, Revision) work correctly without any merge-related changes
  - Write property-based tests capturing observed behavior patterns from Preservation Requirements
  - Test section deduplication: for Control sheet with duplicate section values, verify first entry has value, subsequent have None
  - Test cell style cloning: for all sheets, verify cell styles match template row
  - Test other sheets: for non-affected sheets, verify behavior is unchanged
  - Property-based testing generates many test cases for stronger guarantees
  - Run tests on UNFIXED code
  - **EXPECTED OUTCOME**: Tests PASS (this confirms baseline behavior to preserve)
  - Mark task complete when tests are written, run, and passing on unfixed code
  - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5_

- [~] 3. Fix for horizontal merge conflict

  - [~] 3.1 Remove vertical merge logic from _table_section_helper.py
    - Remove section boundary tracking (`_section_start_row` variable)
    - Remove merge application after each section boundary
    - Remove final merge application after loop
    - Remove unmerge logic before vertical merge
    - Keep section deduplication logic (write value for first entry, None for subsequent)
    - _Bug_Condition: isBugCondition(input) where input.sheet IN ['項目制御仕様', '項目移送一覧', 'イベント一覧', 'バリデーション仕様'] AND horizontalMergesExistInTemplate(input.template_row) AND NOT horizontalMergesClonedToDataRows(input.data_rows)_
    - _Expected_Behavior: allDataRowsHaveHorizontalMerges(result) AND horizontalMergesMatchTemplate(result) from design_
    - _Preservation: Section deduplication logic (write value for first entry, None for subsequent) must remain unchanged_
    - _Requirements: 1.1, 1.5, 2.1, 2.5, 3.5_

  - [~] 3.2 Remove skip_cols_range parameter from row_writer.py
    - Remove `skip_cols_range` parameter from `write_row` function signature
    - Remove parameter passing to `clone_row_styles` function
    - _Bug_Condition: Skip columns logic is no longer needed since vertical merge is removed_
    - _Expected_Behavior: Horizontal merges cloned without skip logic_
    - _Preservation: Cell style cloning continues to work_
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 3.1_

  - [~] 3.3 Remove skip_cols_range parameter from cell_style_cloner.py
    - Remove `skip_cols_range` parameter from `clone_row_styles` function signature
    - Remove conditional check that skips merges overlapping with skip range
    - _Bug_Condition: Skip columns logic prevents horizontal merge cloning_
    - _Expected_Behavior: All horizontal merges cloned from template row_
    - _Preservation: Cell style cloning (non-merge attributes) continues to work_
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 3.1_

  - [~] 3.4 Remove section_merge_end_col parameter from control_writer.py
    - Remove `section_merge_end_col="D"` parameter from `write_table_section` call
    - Keep `dedup_section_field="section"` parameter to maintain deduplication behavior
    - _Bug_Condition: section_merge_end_col triggers vertical merge logic_
    - _Expected_Behavior: Section deduplication without vertical merge_
    - _Preservation: Section deduplication logic continues to work_
    - _Requirements: 1.1, 2.1, 2.5, 3.5_

  - [~] 3.5 Verify bug condition exploration test now passes
    - **Property 1: Expected Behavior** - Horizontal Merges Cloned to Data Rows
    - **IMPORTANT**: Re-run the SAME test from task 1 - do NOT write a new test
    - The test from task 1 encodes the expected behavior
    - When this test passes, it confirms the expected behavior is satisfied
    - Run bug condition exploration test from step 1
    - **EXPECTED OUTCOME**: Test PASSES (confirms bug is fixed)
    - Verify all 4 sheets (Control, Transfer, Events, Validation) have horizontal merges cloned to data rows
    - _Requirements: 2.1, 2.2, 2.3, 2.4_

  - [~] 3.6 Verify preservation tests still pass
    - **Property 2: Preservation** - Section Deduplication and Cell Style Cloning
    - **IMPORTANT**: Re-run the SAME tests from task 2 - do NOT write new tests
    - Run preservation property tests from step 2
    - **EXPECTED OUTCOME**: Tests PASS (confirms no regressions)
    - Confirm section deduplication still works (first entry has value, subsequent have None)
    - Confirm cell styles are still cloned correctly
    - Confirm other sheets are unaffected
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5_

- [~] 4. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.
