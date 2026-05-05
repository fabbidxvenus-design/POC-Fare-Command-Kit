# Implementation Plan

- [x] 1. Write bug condition exploration test
  - **Property 1: Bug Condition** - First Entry Section Value for Sections > SEED_ROWS
  - **CRITICAL**: This test MUST FAIL on unfixed code - failure confirms the bug exists
  - **DO NOT attempt to fix the test or the code when it fails**
  - **NOTE**: This test encodes the expected behavior - it will validate the fix when it passes after implementation
  - **GOAL**: Surface counterexamples that demonstrate the bug exists
  - **Scoped PBT Approach**: Scope the property to sections with > SEED_ROWS entries to ensure reproducibility
  - Test that for any table section input where the first entry of a section is at row index >= (start_row + SEED_ROWS) and dedup_section_field is specified, the section field contains the actual section value (not None)
  - Generate test cases with 4-10 entries per section (> SEED_ROWS)
  - Generate test cases with multiple sections (2-3 sections) each with 4-6 entries
  - Verify first entry of each section has actual section value written
  - Run test on UNFIXED code
  - **EXPECTED OUTCOME**: Test FAILS (this is correct - it proves the bug exists)
  - Document counterexamples found (e.g., "First entry of section with 5 entries writes None instead of actual section value")
  - Mark task complete when test is written, run, and failure is documented
  - _Requirements: 1.1, 1.3, 1.5, 2.1, 2.2_

- [x] 2. Write preservation property tests (BEFORE implementing fix)
  - **Property 2: Preservation** - Subsequent Entry Deduplication and Small Section Behavior
  - **IMPORTANT**: Follow observation-first methodology
  - Observe behavior on UNFIXED code for sections with ≤ SEED_ROWS entries
  - Observe behavior on UNFIXED code for subsequent entries in same section (should write None)
  - Observe behavior on UNFIXED code for section changes (should write new section value)
  - Write property-based tests capturing observed behavior patterns:
    - For sections with 1-3 entries, verify merging behavior is preserved
    - For subsequent entries in any section, verify None is written for deduplication
    - For section boundaries, verify new section value is written
    - For inputs without dedup_section_field, verify no deduplication logic applied
  - Property-based testing generates many test cases for stronger guarantees
  - Run tests on UNFIXED code
  - **EXPECTED OUTCOME**: Tests PASS (this confirms baseline behavior to preserve)
  - Mark task complete when tests are written, run, and passing on unfixed code
  - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6_

- [x] 3. Fix for section dedup merge bug

  - [x] 3.1 Implement the fix in _table_section_helper.py
    - Remove the `_is_first_entry` flag that tracks first entry globally
    - Initialize `_last_section_val` to `[None]` instead of `[object()]` sentinel
    - Modify deduplication logic to detect first entry of each section:
      - Check if `cur != _last_section_val[0]` to detect section boundaries
      - For first entry of each section (section change), write actual section value
      - For subsequent entries in same section, write None for deduplication
    - Ensure logic works consistently for all row positions (within and beyond SEED_ROWS)
    - _Bug_Condition: isBugCondition(input) where len(entries) > SEED_ROWS AND dedup_section_field is specified AND first entry of section writes None_
    - _Expected_Behavior: First entry of each section writes actual section value (not None) regardless of row position_
    - _Preservation: Sections with ≤ SEED_ROWS entries, subsequent entries writing None, section changes, no dedup_section_field cases_
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 2.1, 2.2, 2.3, 2.4, 2.5, 3.1, 3.2, 3.3, 3.4, 3.5, 3.6_

  - [x] 3.2 Verify bug condition exploration test now passes
    - **Property 1: Expected Behavior** - First Entry Section Value for Sections > SEED_ROWS
    - **IMPORTANT**: Re-run the SAME test from task 1 - do NOT write a new test
    - The test from task 1 encodes the expected behavior
    - When this test passes, it confirms the expected behavior is satisfied
    - Run bug condition exploration test from step 1
    - **EXPECTED OUTCOME**: Test PASSES (confirms bug is fixed)
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5_

  - [x] 3.3 Verify preservation tests still pass
    - **Property 2: Preservation** - Subsequent Entry Deduplication and Small Section Behavior
    - **IMPORTANT**: Re-run the SAME tests from task 2 - do NOT write new tests
    - Run preservation property tests from step 2
    - **EXPECTED OUTCOME**: Tests PASS (confirms no regressions)
    - Confirm all tests still pass after fix (no regressions)

- [x] 4. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.
