# Implementation Plan

- [x] 1. Write bug condition exploration test
  - **Property 1: Bug Condition** - S0 Row Offset Not Tracked
  - **CRITICAL**: This test MUST FAIL on unfixed code - failure confirms the bug exists
  - **DO NOT attempt to fix the test or the code when it fails**
  - **NOTE**: This test encodes the expected behavior - it will validate the fix when it passes after implementation
  - **GOAL**: Surface counterexamples that demonstrate `{{layout_rule}}`, `{{layout_composition}}`, `{{layout_transition}}` placeholders remain after `_write_s0` when any S0 block has 2+ elements
  - **Scoped PBT Approach**: Scope the property to the concrete failing case: `layout.functions = ["F1", "F2"]` (1 extra row inserted after row 9, shifting rule template to row 17 while code writes to row 16)
  - Create test file: `tests/unit/test_injector/test_layout_placeholder_leak_bugfix.py`
  - Build a fresh in-memory openpyxl Workbook with placeholder strings pre-written at template rows (row 9 = `{{layout_function}}`, row 16 = `{{layout_rule}}`, row 22 = `{{layout_composition}}`, row 26 = `{{layout_transition}}`)
  - Call `_write_s0(ws, layout, "テスト画面")` with `layout.functions = ["F1", "F2"]` (isBugCondition = True)
  - Assert that no `{{layout_rule}}` placeholder remains anywhere in the worksheet (expected behavior: all placeholders cleared)
  - Also assert for `{{layout_composition}}` and `{{layout_transition}}`
  - Run test on UNFIXED code: `python -m pytest tests/unit/test_injector/test_layout_placeholder_leak_bugfix.py::TestBugConditionExploration -v`
  - **EXPECTED OUTCOME**: Test FAILS (this is correct - it proves the bug exists, showing `{{layout_rule}}` still present at shifted row 17)
  - Document counterexamples found (e.g., `ws.cell(row=17, column=33).value == "{{layout_rule}}"` after call)
  - Mark task complete when test is written, run, and failure is documented
  - _Requirements: 1.1, 1.2_

- [x] 2. Write preservation property tests (BEFORE implementing fix)
  - **Property 2: Preservation** - Single-Element and Empty Layouts Unchanged
  - **IMPORTANT**: Follow observation-first methodology
  - Observe behavior on UNFIXED code for non-buggy inputs (all blocks have 0 or 1 elements)
  - Observe: `_write_s0` with `layout.functions=["F1"], layout.business_rules=["R1"], layout.screen_composition=["C1"], layout.screen_transitions=["T1"]` writes values to rows 9, 16, 22, 26 respectively and clears all placeholders
  - Observe: `_write_s0` with all blocks empty clears placeholders at rows 9, 16, 22, 26 without crash
  - Observe: `write_layout` with `item_list=None` clears section template rows (28, 38, 90) without crash
  - Write property-based test using `hypothesis`: generate Layout where `isBugCondition = False` (each block has 0 or 1 elements) using `st.lists(st.text(), min_size=0, max_size=1)` for each block
  - For each generated layout, run both original `_write_s0` (captured before fix) and fixed `_write_s0` on identical worksheets, assert cell values are identical
  - Add test class `TestPreservationProperties` to `tests/unit/test_injector/test_layout_placeholder_leak_bugfix.py`
  - Run tests on UNFIXED code: `python -m pytest tests/unit/test_injector/test_layout_placeholder_leak_bugfix.py::TestPreservationProperties -v`
  - **EXPECTED OUTCOME**: Tests PASS (this confirms baseline behavior to preserve)
  - Mark task complete when tests are written, run, and passing on unfixed code
  - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5_

- [x] 3. Fix for S0 row offset not tracked in `_write_s0` / not propagated to S1/S2/S3

  - [x] 3.1 Implement the fix in `layout_writer.py`
    - In `_write_s0`: add `s0_offset = 0` before the first block
    - After `_insert_and_clone(ws, _S0_TEMPLATE_ROWS["function"] + s0_offset, functions, AG)`, add `s0_offset += max(0, len(functions) - 1)`
    - Pass `_S0_TEMPLATE_ROWS["rule"] + s0_offset` as template_row for rules block; accumulate `s0_offset += max(0, len(rules) - 1)`
    - Pass `_S0_TEMPLATE_ROWS["composition"] + s0_offset` for composition block; accumulate offset
    - Pass `_S0_TEMPLATE_ROWS["transition"] + s0_offset` for transition block; accumulate offset
    - Change return type annotation from `None` to `int`; add `return s0_offset` at end of `_write_s0`
    - In `write_layout`: capture `s0_row_offset = _write_s0(ws, layout, screen_name_jp)`
    - When computing `title_row` and `item_template_row` for S1/S2/S3: change `title_row = base_title + row_offset` to `title_row = base_title + s0_row_offset + row_offset` and `item_template_row = base_item + s0_row_offset + row_offset`
    - Also apply `s0_row_offset` in the `item_list is None` branch: `_set_cell(ws, title_row + s0_row_offset, ...)` and `_set_cell(ws, item_row + s0_row_offset, ...)`
    - _Bug_Condition: isBugCondition(layout) where total_extra_rows = sum(max(0, len(block)-1) for block in [functions, business_rules, screen_composition, screen_transitions]) > 0_
    - _Expected_Behavior: after write_layout completes, no `{{layout_*}}` placeholder strings remain in the worksheet_
    - _Preservation: all layouts where isBugCondition = False produce identical cell values before and after fix_
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 3.1, 3.2, 3.3, 3.4, 3.5_

  - [x] 3.2 Verify bug condition exploration test now passes
    - **Property 1: Expected Behavior** - S0 Row Offset Not Tracked
    - **IMPORTANT**: Re-run the SAME test from task 1 - do NOT write a new test
    - The test from task 1 encodes the expected behavior (no `{{layout_*}}` placeholders remain)
    - Run: `python -m pytest tests/unit/test_injector/test_layout_placeholder_leak_bugfix.py::TestBugConditionExploration -v`
    - **EXPECTED OUTCOME**: Test PASSES (confirms bug is fixed - `_write_s0` now writes to correct shifted rows)
    - _Requirements: 2.1, 2.2_

  - [x] 3.3 Verify preservation tests still pass
    - **Property 2: Preservation** - Single-Element and Empty Layouts Unchanged
    - **IMPORTANT**: Re-run the SAME tests from task 2 - do NOT write new tests
    - Run: `python -m pytest tests/unit/test_injector/test_layout_placeholder_leak_bugfix.py::TestPreservationProperties -v`
    - **EXPECTED OUTCOME**: Tests PASS (confirms no regressions - single-element and empty layouts still produce identical output)
    - Confirm all tests still pass after fix (no regressions)

- [x] 4. Checkpoint - Ensure all tests pass
  - Run full test suite for the bugfix file: `python -m pytest tests/unit/test_injector/test_layout_placeholder_leak_bugfix.py -v`
  - Run broader injector tests to check for regressions: `python -m pytest tests/unit/test_injector/ -v`
  - Ensure all tests pass, ask the user if questions arise.
