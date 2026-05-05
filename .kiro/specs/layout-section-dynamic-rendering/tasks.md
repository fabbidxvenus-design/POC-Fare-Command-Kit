# Implementation Tasks: Layout Section Dynamic Rendering

## Tasks

- [x] 1. Write bug condition exploration property test
  - [x] 1.1 Create `tests/unit/test_layout_section_bug_exploration.py`
  - [x] 1.2 Write a Hypothesis property test that generates ItemList with 1 or 2 sections and asserts that unused section title cells (col A) are None — this test MUST FAIL on current code to confirm the bug exists
  - [x] 1.3 Run the test with `python -m pytest tests/unit/test_layout_section_bug_exploration.py -v` and confirm it fails (counterexample found)

- [x] 2. Update `_SECTION_DEFS` to include `area_type` row numbers
  - [x] 2.1 In `claude-kit-export/v8_md_to_xlsx/injector/sheet_writers/layout_writer.py`, update `_SECTION_DEFS` to add `area_type` key per section:
    ```python
    _SECTION_DEFS = {
        "S1": {"title": 28, "area_type": 29, "item_start": 31, "slots": 5},
        "S2": {"title": 38, "area_type": 39, "item_start": 41, "slots": 5},
        "S3": {"title": 47, "area_type": 48, "item_start": 50, "slots": 5},
    }
    ```

- [x] 3. Update `_write_section_items()` to accept and write area type
  - [x] 3.1 Add `area_type_row: int` and `area_type: str | None` parameters to `_write_section_items()`
  - [x] 3.2 Write `f"■ {area_type}"` to `(actual_area_type, AF)` cell when `area_type` is not None
  - [x] 3.3 Write `None` to `(actual_area_type, AF)` when `area_type` is None

- [x] 4. Fix `write_layout()` — clear title and area type for unused sections
  - [x] 4.1 In the `else` branch (no data for section), add `_set_cell(ws, actual_title, _COL("A"), None)` to clear the section title cell
  - [x] 4.2 Add `_set_cell(ws, actual_area_type, AF, None)` to clear the area type cell for unused sections
  - [x] 4.3 Update the call to `_write_section_items()` to pass `area_type_row=defn["area_type"]` and `area_type=section_name`

- [x] 5. Write fix verification tests and run all tests
  - [x] 5.1 Create `tests/unit/test_layout_section_fix.py` with unit tests:
    - `test_single_section_no_empty_s2_s3`: 1 section → S2 and S3 title cells are None
    - `test_two_sections_no_empty_s3`: 2 sections → S3 title cell is None
    - `test_three_sections_all_rendered`: 3 sections → all 3 title cells non-None
    - `test_area_type_written_for_rendered_sections`: area type cell starts with "■ " for rendered sections
    - `test_area_type_cleared_for_unused_sections`: area type cell is None for unused sections
  - [x] 5.2 Write a Hypothesis property test (P1+P3): for any N in [1,2,3] sections, exactly N title cells are non-None and the rest are None
  - [x] 5.3 Run `python -m pytest tests/unit/test_layout_section_bug_exploration.py tests/unit/test_layout_section_fix.py -v` and confirm all pass
  - [x] 5.4 Run full test suite `python -m pytest tests/unit/ -v` to confirm no regressions
