# Field Annotation Matching Fix - Bugfix Design

## Overview

The annotation system fails to match MD field names to DOM elements because field names in MD specification files don't match DOM labels exactly (e.g., MD has "得意先名" but DOM has "業者名"). This causes numbered annotation circles to be placed at incorrect positions using a hardcoded even-distribution formula instead of actual DOM coordinates.

The fix implements a multi-strategy matching approach: (1) exact match, (2) fuzzy match with adaptive thresholds, (3) field order fallback. This ensures robust field matching across different screen types (forms with labels, forms with placeholders, datagrids with aria-labels) and handles DOM structure variations.

## Glossary

- **Bug_Condition (C)**: The condition that triggers the bug - when MD field names don't match DOM labels exactly, causing field matching to fail
- **Property (P)**: The desired behavior when field matching is attempted - annotations should be placed at correct DOM coordinates using multiple matching strategies
- **Preservation**: Existing fallback behavior (hardcoded formula when field_bboxes is empty) and non-annotation workflows that must remain unchanged
- **find_field_bboxes()**: The function in `capturer/browser_driver.py` that queries DOM elements and performs fuzzy matching to locate field bounding boxes
- **annotate_section()**: The function in `capturer/annotator.py` that draws numbered circles on section screenshots using field_bboxes coordinates
- **Matching Strategy**: A method for associating MD field names with DOM elements (exact match, fuzzy match, or field order)
- **Confidence Threshold**: Minimum rapidfuzz partial_ratio score (0.0-1.0) required to accept a fuzzy match

## Bug Details

### Bug Condition

The bug manifests when MD field names differ from DOM label text, causing the fuzzy matching algorithm to fail. The `find_field_bboxes()` function queries DOM elements correctly but cannot match them to MD field names because:
1. Field names use different terminology (e.g., "得意先名" vs "業者名")
2. Field names have different prefixes/suffixes (e.g., "出社時間" vs "標準出社時間")
3. Some screens use placeholders instead of labels (e.g., DriverMaster edit form)
4. Fuzzy matching threshold (0.4) is too strict for partial matches

**Formal Specification:**
```
FUNCTION isBugCondition(input)
  INPUT: input of type FieldMatchingAttempt
  OUTPUT: boolean
  
  RETURN input.md_field_name NOT IN dom_labels_exact
         AND fuzzy_score(input.md_field_name, best_dom_label) < confidence_threshold
         AND field_bboxes_result is empty or incomplete
         AND fallback_to_hardcoded_formula is triggered
END FUNCTION
```

### Examples

- **TokuisakiMaster**: MD field "得意先名" vs DOM label "業者名" → No match (completely different words) → Annotation placed at hardcoded position (94px off)
- **DriverMaster Data Grid**: MD field "出社時間" vs DOM aria-label "標準出社時間" → Partial match score 0.45 < threshold 0.4 → Annotation placed at hardcoded position (150px off)
- **DriverMaster Edit Form**: MD field "ドライバーCD" vs DOM placeholder "例: DRV001" → No label text available → Annotation placed at hardcoded position (200px off)
- **Edge case - Multi-column layout**: Field in right half of screen → Annotation should be placed to the left of field (cx = bbox.x - 40) instead of right (cx = bbox.x + 30)

## Expected Behavior

### Preservation Requirements

**Unchanged Behaviors:**
- When field_bboxes is empty or None, the system must continue to use hardcoded even-distribution formula as last resort fallback
- When capturing screenshots without annotation (annotate=False), the system must continue to skip field matching entirely
- When capturing overview screenshots (S0), the system must continue to annotate section bounding boxes without field-level matching
- When field matching succeeds with current implementation (exact or high-confidence fuzzy match), the system must continue to place annotations at correct DOM coordinates

**Scope:**
All inputs that do NOT involve field name mismatches should be completely unaffected by this fix. This includes:
- Screens where MD field names match DOM labels exactly
- Overview screenshots (S0) that only use section-level bounding boxes
- Non-annotation workflows (annotate=False parameter)
- Fallback behavior when field_bboxes is intentionally empty

## Hypothesized Root Cause

Based on the bug description and memory context, the most likely issues are:

1. **Insufficient Matching Strategies**: The current implementation only uses fuzzy matching with a single threshold (0.4), which fails when:
   - Field names use completely different terminology
   - Field names have significant prefix/suffix differences
   - DOM uses placeholders instead of labels

2. **Fixed Confidence Threshold**: The threshold 0.4 is too strict for partial matches but may be too lenient for false positives. Different screen types need different thresholds:
   - Forms with labels: can use higher threshold (0.6)
   - Datagrids with aria-labels: need medium threshold (0.4)
   - Forms with placeholders: need lower threshold (0.3) or alternative strategy

3. **No Fallback to Field Order**: When fuzzy matching fails completely, the system should fall back to matching by field order (1st MD field → 1st DOM input, 2nd → 2nd, etc.)

4. **Incomplete Text Source Queries**: The current implementation queries 7 text sources but may miss some DOM patterns:
   - Ant Design form-item labels (✅ already queried)
   - Placeholders (✅ already queried)
   - Aria-labels (✅ already queried with cleaning)
   - Button inner text (✅ already queried)
   - Missing: data-* attributes, title attributes, adjacent text nodes

## Correctness Properties

Property 1: Bug Condition - Multi-Strategy Field Matching

_For any_ field matching attempt where the MD field name differs from DOM label text (isBugCondition returns true), the fixed find_field_bboxes function SHALL successfully match fields using multiple strategies in order: (1) exact match, (2) fuzzy match with adaptive thresholds, (3) field order fallback, resulting in annotations placed at correct DOM coordinates within ±10px tolerance.

**Validates: Requirements 2.1, 2.2, 2.3, 2.4**

Property 2: Preservation - Fallback Behavior and Non-Annotation Workflows

_For any_ input where field matching is not attempted or field_bboxes is intentionally empty (isBugCondition returns false), the fixed code SHALL produce exactly the same behavior as the original code, preserving the hardcoded even-distribution formula fallback, non-annotation workflows (annotate=False), and overview screenshot annotation (S0).

**Validates: Requirements 3.1, 3.2, 3.3, 3.4**

## Fix Implementation

### Changes Required

Assuming our root cause analysis is correct:

**File**: `capturer/browser_driver.py`

**Function**: `find_field_bboxes()`

**Specific Changes**:
1. **Add Exact Match Strategy**: Before fuzzy matching, check if any DOM text source matches MD field name exactly (case-insensitive, whitespace-normalized)
   - If exact match found, use it immediately (confidence = 1.0)
   - Skip fuzzy matching for this field

2. **Implement Adaptive Threshold**: Adjust confidence threshold based on DOM structure detected
   - If form-item labels present: use threshold 0.6 (high confidence)
   - If aria-labels present: use threshold 0.4 (medium confidence)
   - If only placeholders present: use threshold 0.3 (low confidence)
   - Detection: count elements with each text source type, use majority

3. **Add Field Order Fallback**: After fuzzy matching, if any fields remain unmatched:
   - Sort unmatched MD fields by item_number
   - Sort unmatched DOM elements by y-coordinate (top to bottom), then x-coordinate (left to right)
   - Match 1st unmatched MD field → 1st unmatched DOM element, etc.
   - Log warning: "Using field order fallback for field X"

4. **Expand Text Source Queries**: Add additional DOM text sources to JavaScript query
   - Query data-label, data-field-name, data-name attributes
   - Query title attribute
   - Query adjacent text nodes (previousSibling, nextSibling)

5. **Improve Fuzzy Matching Algorithm**: Use multiple rapidfuzz scoring methods and take the best
   - partial_ratio (current): good for substring matches
   - token_sort_ratio: good for word order differences
   - token_set_ratio: good for extra words
   - Take max score across all methods

### Changes Required (continued)

**File**: `capturer/annotator.py`

**Function**: `annotate_section()`

**Specific Changes**:
1. **No changes required**: The function already handles field_bboxes correctly with fallback logic
   - Uses real DOM coordinates when field_bboxes[i] is not None
   - Falls back to hardcoded formula when field_bboxes[i] is None
   - Logs warning when field_bboxes is incomplete

**File**: `capturer/orchestrator.py`

**Function**: `_collect_field_bboxes()`

**Specific Changes**:
1. **No changes required**: The function already calls browser_driver.find_field_bboxes() and logs warnings for unmatched fields
   - Integration point is correct
   - Logging is sufficient for debugging

## Testing Strategy

### Validation Approach

The testing strategy follows a two-phase approach: first, surface counterexamples that demonstrate the bug on unfixed code, then verify the fix works correctly and preserves existing behavior.

### Exploratory Bug Condition Checking

**Goal**: Surface counterexamples that demonstrate the bug BEFORE implementing the fix. Confirm or refute the root cause analysis. If we refute, we will need to re-hypothesize.

**Test Plan**: Write tests that simulate field matching attempts with MD field names that don't match DOM labels exactly. Run these tests on the UNFIXED code to observe failures and understand the root cause.

**Test Cases**:
1. **TokuisakiMaster Mismatch Test**: MD field "得意先名" vs DOM label "業者名" (will fail on unfixed code - no match)
2. **DriverMaster Partial Match Test**: MD field "出社時間" vs DOM aria-label "標準出社時間" (will fail on unfixed code - score below threshold)
3. **DriverMaster Placeholder Test**: MD field "ドライバーCD" vs DOM placeholder "例: DRV001" (will fail on unfixed code - no label text)
4. **Multi-Column Layout Test**: Field in right half of screen (may fail on unfixed code - incorrect circle position)

**Expected Counterexamples**:
- Field matching returns empty list or incomplete list
- Possible causes: fuzzy score below threshold, no label text available, different terminology used

### Fix Checking

**Goal**: Verify that for all inputs where the bug condition holds, the fixed function produces the expected behavior.

**Pseudocode:**
```
FOR ALL input WHERE isBugCondition(input) DO
  result := find_field_bboxes_fixed(input.section_selector, input.field_names)
  ASSERT len(result) == len(input.field_names)  // All fields matched
  ASSERT all(bbox.x > 0 AND bbox.y > 0 FOR bbox IN result)  // Valid coordinates
  ASSERT annotation_position_within_tolerance(result, actual_field_position, tolerance=10)
END FOR
```

### Preservation Checking

**Goal**: Verify that for all inputs where the bug condition does NOT hold, the fixed function produces the same result as the original function.

**Pseudocode:**
```
FOR ALL input WHERE NOT isBugCondition(input) DO
  ASSERT find_field_bboxes_original(input) = find_field_bboxes_fixed(input)
END FOR
```

**Testing Approach**: Property-based testing is recommended for preservation checking because:
- It generates many test cases automatically across the input domain
- It catches edge cases that manual unit tests might miss
- It provides strong guarantees that behavior is unchanged for all non-buggy inputs

**Test Plan**: Observe behavior on UNFIXED code first for exact matches and high-confidence fuzzy matches, then write property-based tests capturing that behavior.

**Test Cases**:
1. **Exact Match Preservation**: Observe that exact matches work correctly on unfixed code, then write test to verify this continues after fix
2. **High-Confidence Fuzzy Match Preservation**: Observe that fuzzy matches with score > 0.6 work correctly on unfixed code, then write test to verify this continues after fix
3. **Empty field_bboxes Preservation**: Observe that hardcoded formula is used when field_bboxes is empty on unfixed code, then write test to verify this continues after fix
4. **Non-Annotation Workflow Preservation**: Observe that annotate=False skips field matching on unfixed code, then write test to verify this continues after fix

### Unit Tests

- Test exact match strategy with case-insensitive comparison
- Test adaptive threshold selection based on DOM structure
- Test field order fallback with unmatched fields
- Test expanded text source queries (data-* attributes, title, adjacent text)
- Test improved fuzzy matching with multiple scoring methods
- Test multi-column layout circle positioning (left vs right)

### Property-Based Tests

- Generate random MD field names and DOM labels with varying similarity scores, verify correct matching strategy is used
- Generate random DOM structures (forms with labels, forms with placeholders, datagrids), verify adaptive threshold is selected correctly
- Generate random field orders and verify field order fallback produces correct matches
- Test that all non-buggy inputs (exact matches, high-confidence fuzzy matches) continue to work across many scenarios

### Integration Tests

- Test full capture pipeline with TokuisakiMaster MD file (field name mismatch)
- Test full capture pipeline with DriverMaster MD file (placeholder-only form)
- Test full capture pipeline with screen that has exact matches (preservation)
- Test that annotations are placed within ±10px tolerance of actual field positions
