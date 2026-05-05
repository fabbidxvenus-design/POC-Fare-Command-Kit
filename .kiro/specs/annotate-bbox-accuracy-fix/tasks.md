# Implementation Plan

- [x] 1. Write bug condition exploration test
  - **Property 1: Bug Condition** - Field Annotation Uses Hardcoded Formula Instead of Real DOM Coordinates
  - **CRITICAL**: This test MUST FAIL on unfixed code - failure confirms the bug exists
  - **DO NOT attempt to fix the test or the code when it fails**
  - **NOTE**: This test encodes the expected behavior - it will validate the fix when it passes after implementation
  - **GOAL**: Surface counterexamples that demonstrate numbered circles are positioned using hardcoded formula instead of actual field positions
  - **Scoped PBT Approach**: Test concrete failing cases - sections with varying field heights, multi-column layouts, sparse layouts
  - Test that `annotate_section()` uses hardcoded formula `y = step * (i + 1)` instead of DOM field bboxes
  - Verify numbered circles are misaligned with actual field positions (measure pixel offsets)
  - Test cases: varying field heights (textarea vs input), multi-column layout (2 columns), sparse layout (fields at top, whitespace at bottom), single field at top
  - Run test on UNFIXED code
  - **EXPECTED OUTCOME**: Test FAILS (this is correct - it proves the bug exists)
  - Document counterexamples found: circle positions vs actual field centers, pixel offsets
  - Mark task complete when test is written, run, and failure is documented
  - _Requirements: 1.1, 1.2, 1.3, 1.4_

- [x] 2. Write preservation property tests (BEFORE implementing fix)
  - **Property 2: Preservation** - Non-Field-Annotation Behavior Unchanged
  - **IMPORTANT**: Follow observation-first methodology
  - Observe behavior on UNFIXED code for non-field-annotation operations
  - Test S0 overview annotation (section bboxes with colored borders and labels)
  - Test screenshot capture without annotation (`--no-annotate` flag)
  - Test full pipeline flow (login → navigate → setup → collect bbox → capture)
  - Test XLSX embedding (section_anchors, image positioning, height calculation)
  - Test annotation visual style (red circles #FF0000, white text #FFFFFF, diameter 24px)
  - Test fallback behavior (log warning when bbox not found, use viewport screenshot)
  - Write property-based tests capturing observed behavior patterns from Preservation Requirements
  - Property-based testing generates many test cases for stronger guarantees
  - Run tests on UNFIXED code
  - **EXPECTED OUTCOME**: Tests PASS (this confirms baseline behavior to preserve)
  - Mark task complete when tests are written, run, and passing on unfixed code
  - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7, 3.8, 3.9, 3.10_

- [ ] 3. Fix for field annotation bbox accuracy

  - [x] 3.1 Add FieldBBox data model to models.py
    - Define `FieldBBox` dataclass with fields: field_name, item_number, x, y, width, height
    - Add type hints and docstring
    - _Bug_Condition: isBugCondition(input) where annotate_section() uses hardcoded formula instead of DOM coordinates_
    - _Expected_Behavior: FieldBBox stores real DOM bounding box coordinates for each field_
    - _Preservation: No impact on existing models (SectionBBox, ScreenCapturePlan)_
    - _Requirements: 2.1, 2.2_

  - [x] 3.2 Add find_field_bboxes() method to browser_driver.py
    - Accept section selector and list of field names/selectors
    - Use JavaScript querySelectorAll() to find field elements (input, textarea, select, button, [role="button"], .ant-input, .ant-select)
    - Implement fuzzy text matching using rapidfuzz.fuzz.partial_ratio() to match field names to DOM elements
    - Extract visible text from labels, placeholders, aria-labels
    - Set confidence threshold (0.6) to avoid false matches
    - Return list of FieldBBox objects with coordinates
    - Handle cases where field elements are not found (log warning, skip)
    - _Bug_Condition: isBugCondition(input) where DOM field bboxes are not queried_
    - _Expected_Behavior: find_field_bboxes() returns accurate DOM coordinates for each field_
    - _Preservation: No impact on existing find_section_bbox() or find_section_by_text() methods_
    - _Requirements: 2.1, 2.2, 2.3_

  - [x] 3.3 Add _collect_field_bboxes() method to orchestrator.py
    - Create method similar to _collect_section_bboxes() but for fields within sections
    - Accept SectionCapturePlan with items list
    - Call browser_driver.find_field_bboxes() with section selector and field names
    - Return list of FieldBBox objects
    - Log warnings for fields not found in DOM
    - _Bug_Condition: isBugCondition(input) where field bboxes are not collected during capture flow_
    - _Expected_Behavior: _collect_field_bboxes() collects DOM coordinates for all fields in section_
    - _Preservation: No impact on existing _collect_section_bboxes() or capture flow_
    - _Requirements: 2.1, 2.2_

  - [x] 3.4 Integrate field bbox collection into capture flow
    - Modify run() method in orchestrator.py
    - After collecting section bboxes, collect field bboxes for each section
    - Store field bboxes in dict keyed by section name
    - Pass field bboxes to _safe_annotate_section() along with image path
    - Update _safe_annotate_section() signature to accept field_bboxes parameter
    - _Bug_Condition: isBugCondition(input) where field bboxes are not passed to annotate_section()_
    - _Expected_Behavior: Field bboxes are collected and passed to annotation step_
    - _Preservation: Capture flow order unchanged (login → navigate → setup → collect bbox → capture S1..SN → capture S0)_
    - _Requirements: 2.1, 2.2, 3.1_

  - [x] 3.5 Update annotate_section() in annotator.py to use real DOM coordinates
    - Update method signature to accept field_bboxes parameter: `field_bboxes: List[FieldBBox] | None = None`
    - Replace hardcoded formula `y = step * (i + 1)` with real DOM coordinates
    - Use `field_bboxes[i].y + field_bboxes[i].height // 2` for vertical center positioning
    - Use `field_bboxes[i].x + 30` for x-coordinate (offset from left edge)
    - Handle multi-column layouts: if field is in right half (x > section_width / 2), position circle to the left
    - Add fallback logic: if field_bboxes is None or incomplete, use old hardcoded formula with warning log
    - Ensure circles don't go off-screen (clamp to image bounds)
    - _Bug_Condition: isBugCondition(input) where y = step * (i + 1) is used instead of DOM coordinates_
    - _Expected_Behavior: Numbered circles positioned at actual field coordinates from DOM bounding rectangles_
    - _Preservation: Visual style unchanged (red circles #FF0000, white text #FFFFFF, diameter 24px), fallback behavior preserved_
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 3.4, 3.5_

  - [x] 3.6 Verify bug condition exploration test now passes
    - **Property 1: Expected Behavior** - Field Annotation Uses Real DOM Coordinates
    - **IMPORTANT**: Re-run the SAME test from task 1 - do NOT write a new test
    - The test from task 1 encodes the expected behavior
    - When this test passes, it confirms the expected behavior is satisfied
    - Run bug condition exploration test from step 1
    - Verify numbered circles are positioned at actual field centers (within 50px tolerance)
    - Test cases should now pass: varying field heights, multi-column layout, sparse layout, single field
    - **EXPECTED OUTCOME**: Test PASSES (confirms bug is fixed)
    - _Requirements: 2.1, 2.2, 2.3, 2.4_

  - [ ] 3.7 Verify preservation tests still pass
    - **Property 2: Preservation** - Non-Field-Annotation Behavior Unchanged
    - **IMPORTANT**: Re-run the SAME tests from task 2 - do NOT write new tests
    - Run preservation property tests from step 2
    - Verify S0 overview annotation unchanged (same bbox positions, colors, labels)
    - Verify screenshot capture without annotation produces identical results
    - Verify full pipeline flow executes same steps in same order
    - Verify XLSX embedding produces identical structure and image positions
    - Verify annotation visual style unchanged (red circles, white text, diameter)
    - Verify fallback behavior unchanged (log warning, use viewport screenshot)
    - **EXPECTED OUTCOME**: Tests PASS (confirms no regressions)
    - Confirm all tests still pass after fix (no regressions)
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7, 3.8, 3.9, 3.10_

- [ ] 4. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.
