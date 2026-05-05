# Implementation Plan

- [x] 1. Write bug condition exploration test
  - **Property 1: Bug Condition** - Multi-Strategy Field Matching
  - **CRITICAL**: This test MUST FAIL on unfixed code - failure confirms the bug exists
  - **DO NOT attempt to fix the test or the code when it fails**
  - **NOTE**: This test encodes the expected behavior - it will validate the fix when it passes after implementation
  - **GOAL**: Surface counterexamples that demonstrate field matching failures
  - **Scoped PBT Approach**: Test concrete failing cases (TokuisakiMaster "得意先名" vs "業者名", DriverMaster "出社時間" vs "標準出社時間")
  - Test that find_field_bboxes() fails to match fields when MD names differ from DOM labels
  - Test cases: (1) Complete terminology mismatch, (2) Partial match below threshold, (3) Placeholder-only forms
  - Run test on UNFIXED code
  - **EXPECTED OUTCOME**: Test FAILS (this is correct - it proves the bug exists)
  - Document counterexamples found: empty or incomplete field_bboxes lists
  - Mark task complete when test is written, run, and failure is documented
  - _Requirements: 1.1, 1.2, 1.3, 1.4_

- [x] 2. Write preservation property tests (BEFORE implementing fix)
  - **Property 2: Preservation** - Fallback Behavior and Non-Annotation Workflows
  - **IMPORTANT**: Follow observation-first methodology
  - Observe behavior on UNFIXED code for exact matches and high-confidence fuzzy matches
  - Write property-based tests capturing observed behavior patterns:
    - (1) Exact matches continue to work correctly
    - (2) High-confidence fuzzy matches (score > 0.6) continue to work correctly
    - (3) Empty field_bboxes triggers hardcoded formula fallback
    - (4) annotate=False skips field matching entirely
    - (5) Overview screenshots (S0) use section-level bounding boxes only
  - Property-based testing generates many test cases for stronger guarantees
  - Run tests on UNFIXED code
  - **EXPECTED OUTCOME**: Tests PASS (this confirms baseline behavior to preserve)
  - Mark task complete when tests are written, run, and passing on unfixed code
  - _Requirements: 3.1, 3.2, 3.3, 3.4_

- [x] 3. Fix for field annotation matching failures

  - [x] 3.1 Add exact match strategy before fuzzy matching
    - In find_field_bboxes(), check for exact matches first (case-insensitive, whitespace-normalized)
    - If exact match found, use it immediately with confidence = 1.0
    - Skip fuzzy matching for exact-matched fields
    - _Bug_Condition: isBugCondition(input) where MD field name differs from DOM label_
    - _Expected_Behavior: All fields matched using multi-strategy approach_
    - _Preservation: Exact matches continue to work as before_
    - _Requirements: 2.1, 2.4_

  - [x] 3.2 Implement adaptive threshold based on DOM structure
    - Detect DOM structure type by counting text source types (form-item labels, aria-labels, placeholders)
    - Set threshold based on majority type: 0.6 for form-item labels, 0.4 for aria-labels, 0.3 for placeholders
    - Apply adaptive threshold to fuzzy matching
    - _Bug_Condition: isBugCondition(input) where fuzzy score is below fixed threshold 0.4_
    - _Expected_Behavior: Fields matched with appropriate threshold for DOM structure_
    - _Preservation: High-confidence matches continue to work_
    - _Requirements: 2.1, 2.3, 2.4_

  - [x] 3.3 Add field order fallback for unmatched fields
    - After fuzzy matching, identify unmatched MD fields and unmatched DOM elements
    - Sort unmatched MD fields by item_number
    - Sort unmatched DOM elements by y-coordinate (top to bottom), then x-coordinate (left to right)
    - Match 1st unmatched MD field → 1st unmatched DOM element, etc.
    - Log warning: "Using field order fallback for field X"
    - _Bug_Condition: isBugCondition(input) where fuzzy matching fails completely_
    - _Expected_Behavior: Fields matched by position order as last resort_
    - _Preservation: Fallback to hardcoded formula only when field_bboxes is empty_
    - _Requirements: 2.1, 2.4_

  - [x] 3.4 Expand text source queries
    - Add data-label, data-field-name, data-name attribute queries to JavaScript
    - Add title attribute query
    - Add adjacent text node queries (previousSibling, nextSibling)
    - Include new text sources in fuzzy matching candidates
    - _Bug_Condition: isBugCondition(input) where standard text sources don't contain field name_
    - _Expected_Behavior: Fields matched using expanded text sources_
    - _Preservation: Existing text sources continue to work_
    - _Requirements: 2.2, 2.4_

  - [x] 3.5 Improve fuzzy matching with multiple rapidfuzz methods
    - Use partial_ratio (current), token_sort_ratio, and token_set_ratio
    - Take max score across all three methods for each field-text pair
    - Use best score for threshold comparison
    - _Bug_Condition: isBugCondition(input) where partial_ratio alone gives low score_
    - _Expected_Behavior: Fields matched using best scoring method_
    - _Preservation: Existing matches continue to work with same or better scores_
    - _Requirements: 2.1, 2.3, 2.4_

  - [x] 3.6 Verify bug condition exploration test now passes
    - **Property 1: Expected Behavior** - Multi-Strategy Field Matching
    - **IMPORTANT**: Re-run the SAME test from task 1 - do NOT write a new test
    - The test from task 1 encodes the expected behavior
    - When this test passes, it confirms the expected behavior is satisfied
    - Run bug condition exploration test from step 1
    - **EXPECTED OUTCOME**: Test PASSES (confirms bug is fixed)
    - Verify all field matching test cases now succeed: (1) terminology mismatch, (2) partial match, (3) placeholder-only forms
    - _Requirements: 2.1, 2.2, 2.3, 2.4_

  - [x] 3.7 Verify preservation tests still pass
    - **Property 2: Preservation** - Fallback Behavior and Non-Annotation Workflows
    - **IMPORTANT**: Re-run the SAME tests from task 2 - do NOT write new tests
    - Run preservation property tests from step 2
    - **EXPECTED OUTCOME**: Tests PASS (confirms no regressions)
    - Confirm all preservation test cases still pass: (1) exact matches, (2) high-confidence fuzzy matches, (3) empty field_bboxes fallback, (4) annotate=False, (5) overview screenshots
    - _Requirements: 3.1, 3.2, 3.3, 3.4_

- [x] 4. Checkpoint - Ensure all tests pass
  - Run all bug condition exploration tests - expect PASS
  - Run all preservation property tests - expect PASS
  - Run integration tests with TokuisakiMaster and DriverMaster MD files
  - Verify annotations are placed within ±10px tolerance of actual field positions
  - Ask the user if questions arise
