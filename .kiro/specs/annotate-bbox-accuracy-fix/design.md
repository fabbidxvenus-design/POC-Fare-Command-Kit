# Field Annotation BBox Accuracy Fix - Bugfix Design

## Overview

The capturer pipeline currently uses a hardcoded mathematical formula to position numbered circles on section screenshots, distributing them evenly regardless of actual field positions. This causes annotation misalignment, especially for sections with varying field heights or complex layouts.

The fix will query the DOM to obtain real bounding boxes for each field element, then use those coordinates to position numbered circles accurately. This ensures annotations align precisely with field positions on screenshots.

## Glossary

- **Bug_Condition (C)**: The condition that triggers the bug - when `annotate_section()` uses hardcoded formula `y = step * (i + 1)` instead of querying DOM for field positions
- **Property (P)**: The desired behavior - numbered circles positioned at actual field coordinates from DOM bounding rectangles
- **Preservation**: Existing capture pipeline flow, S0 bbox annotation, XLSX embedding, and visual styling that must remain unchanged
- **FieldBBox**: New data model storing bounding box coordinates (x, y, width, height) for individual field elements within a section
- **SectionBBox**: Existing model for section-level bounding boxes (used in S0 overview annotation)
- **annotate_section()**: Function in `capturer/annotator.py` that draws numbered circles on section screenshots
- **_collect_section_bboxes()**: Function in `capturer/orchestrator.py` that queries DOM for section bounding boxes

## Bug Details

### Bug Condition

The bug manifests when the annotator draws numbered circles on section screenshots (S1, S2, ..., SN). The `annotate_section()` function calculates y-coordinates using a hardcoded formula that distributes circles evenly, ignoring actual field positions in the DOM.

**Formal Specification:**
```
FUNCTION isBugCondition(input)
  INPUT: input of type (img_path: Path, items: List[str])
  OUTPUT: boolean
  
  RETURN len(items) > 0
         AND annotate_section() is called
         AND y_coordinate is calculated as: y = (img_height // (n_items + 1)) * (i + 1)
         AND NOT using_dom_field_bboxes
END FUNCTION
```

### Examples

- **Example 1**: Section "検索条件エリア" has 5 fields with varying heights (text input: 32px, textarea: 80px, date picker: 32px, select: 32px, button: 40px). Hardcoded formula places circles at y=[150, 300, 450, 600, 750] for 900px height, but actual field centers are at y=[50, 130, 250, 320, 400]. Misalignment ranges from 20px to 350px.

- **Example 2**: Section "一覧表示エリア" has a table with 10 rows. Hardcoded formula distributes circles evenly across the entire section height, but all row fields are clustered in the top 60% of the section (bottom 40% is pagination controls). Circles 7-10 point to empty space instead of actual rows.

- **Example 3**: Section "詳細入力エリア" uses a 2-column layout with 8 fields. Hardcoded formula places all circles in a vertical line on the left, but fields 5-8 are in the right column. Circles 5-8 are horizontally misaligned by ~600px.

- **Edge Case**: Section with only 1 field. Hardcoded formula places circle at vertical center (y = h/2), but if the field is a header at the top (y = 30), the circle is misaligned by ~420px for a 900px section.

## Expected Behavior

### Preservation Requirements

**Unchanged Behaviors:**
- Full capture pipeline flow (login → navigate → setup → collect bbox → capture S1..SN → capture S0) must continue to work
- S0 overview bbox annotation with colored borders and section labels must remain unchanged
- Screenshot capture methods (full-page, bbox crop, viewport) must continue to work
- XLSX embedding logic (section_anchors, image positioning, height calculation) must remain unchanged
- Annotation visual style (red circles #FF0000, white text #FFFFFF, circle diameter 24px) must remain unchanged
- Fallback behavior when bbox not found (log warning, use viewport screenshot) must continue to work
- `--no-annotate` flag must continue to skip annotation step

**Scope:**
All inputs that do NOT involve section field annotation (annotate_section) should be completely unaffected by this fix. This includes:
- S0 overview annotation (annotate_overview with section bboxes)
- Screenshot capture without annotation
- DOM bbox collection for sections (find_section_bbox)
- Setup flow execution and navigation

## Hypothesized Root Cause

Based on the bug description, the root cause is clear:

1. **Missing DOM Query for Field Bboxes**: The `annotate_section()` function does not query the DOM to obtain bounding rectangles for individual field elements. It only receives a list of field names (strings) without position information.

2. **Hardcoded Distribution Formula**: The function uses `step = h // (n_items + 1)` and `y = step * (i + 1)` to calculate y-coordinates, which assumes fields are evenly distributed vertically. This assumption breaks for:
   - Fields with varying heights (textarea vs input)
   - Multi-column layouts (fields in right column)
   - Sections with whitespace or non-field content (pagination, headers)

3. **No Field Selector Information**: The orchestrator does not collect or pass CSS selectors for individual fields to the browser driver. The `SectionCapturePlan.items` list contains only field names extracted from markdown, not selectors.

4. **Architecture Gap**: The existing `_collect_section_bboxes()` method in orchestrator queries DOM for section-level bboxes, but there is no equivalent method for field-level bboxes within sections.

## Correctness Properties

Property 1: Bug Condition - Field Annotation Uses Real DOM Coordinates

_For any_ section screenshot where `annotate_section()` is called with a non-empty items list, the fixed function SHALL query the DOM to obtain bounding rectangles for each field element, and SHALL position numbered circles at the center (or top-left) of each field's actual bounding box coordinates.

**Validates: Requirements 2.1, 2.2, 2.3, 2.4**

Property 2: Preservation - Non-Field-Annotation Behavior

_For any_ capture operation that does NOT involve section field annotation (S0 overview annotation, screenshot capture without annotation, section bbox collection), the fixed code SHALL produce exactly the same behavior as the original code, preserving all existing functionality for capture pipeline flow, S0 bbox annotation, XLSX embedding, and visual styling.

**Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7, 3.8, 3.9, 3.10**

## Fix Implementation

### Changes Required

Assuming our root cause analysis is correct:

**File**: `capturer/models.py`

**Changes**:
1. **Add FieldBBox Data Model**: Define a new dataclass to store field bounding box coordinates
   ```python
   @dataclass
   class FieldBBox:
       field_name: str          # e.g. "運送会社コード"
       item_number: int         # 1-indexed position in items list
       x: int                   # left edge coordinate
       y: int                   # top edge coordinate
       width: int               # bounding box width
       height: int              # bounding box height
   ```

**File**: `capturer/browser_driver.py`

**Function**: Add new method `find_field_bboxes()`

**Specific Changes**:
1. **Add Field BBox Query Method**: Create a method to query DOM for field element bounding boxes within a section
   - Accept section selector and list of field names/selectors
   - Use JavaScript `querySelectorAll()` to find field elements
   - Use fuzzy text matching (similar to `find_section_by_text()`) to match field names to DOM elements
   - Return list of bounding rectangles with field identifiers
   - Handle cases where field elements are not found (log warning, skip)

2. **Field Matching Strategy**: Implement fuzzy matching for field elements
   - Query common field selectors: `input`, `textarea`, `select`, `button`, `[role="button"]`, `.ant-input`, `.ant-select`, etc.
   - Extract visible text from labels, placeholders, aria-labels
   - Use `rapidfuzz.fuzz.partial_ratio()` to match field names from markdown to DOM elements
   - Set confidence threshold (e.g., 0.6) to avoid false matches

**File**: `capturer/orchestrator.py`

**Function**: Add new method `_collect_field_bboxes()`

**Specific Changes**:
1. **Add Field BBox Collection**: Create a method similar to `_collect_section_bboxes()` but for fields within sections
   - Accept a `SectionCapturePlan` with items list
   - Call `browser_driver.find_field_bboxes()` with section selector and field names
   - Return list of `FieldBBox` objects
   - Log warnings for fields not found in DOM

2. **Integrate into Capture Flow**: Modify the S1..SN capture loop in `run()` method
   - After collecting section bboxes, collect field bboxes for each section
   - Pass field bboxes to `_safe_annotate_section()` along with image path
   - Store field bboxes in a dict keyed by section name for quick lookup

3. **Update Annotation Call**: Modify `_safe_annotate_section()` signature
   - Add parameter: `field_bboxes: List[FieldBBox] | None = None`
   - Pass field bboxes to `annotator.annotate_section()`

**File**: `capturer/annotator.py`

**Function**: `annotate_section()`

**Specific Changes**:
1. **Update Method Signature**: Add field_bboxes parameter
   ```python
   def annotate_section(
       self,
       img_path: Path,
       items: List[str],
       field_bboxes: List[FieldBBox] | None = None,
   ) -> None:
   ```

2. **Replace Hardcoded Formula**: Remove the hardcoded y-coordinate calculation
   - OLD: `step = h // (n_items + 1); y = step * (i + 1)`
   - NEW: Use `field_bboxes[i].y + field_bboxes[i].height // 2` for center positioning

3. **Add Fallback Logic**: Handle cases where field_bboxes is None or incomplete
   - If `field_bboxes is None`, fall back to old hardcoded formula (for backward compatibility)
   - If `len(field_bboxes) < len(items)`, use bbox for available fields, fallback for missing ones
   - Log warning when falling back to hardcoded positioning

4. **Update Circle Positioning**: Use real DOM coordinates
   - x-coordinate: Use `field_bboxes[i].x + 30` (offset from left edge) or `field_bboxes[i].x - 40` (to the left of field)
   - y-coordinate: Use `field_bboxes[i].y + field_bboxes[i].height // 2` (vertical center of field)
   - Ensure circles don't go off-screen (clamp to image bounds)

5. **Handle Multi-Column Layouts**: Adjust x-coordinate based on field position
   - If field is in right half of section (x > section_width / 2), position circle to the left of field
   - If field is in left half, position circle to the right or inside field area

## Testing Strategy

### Validation Approach

The testing strategy follows a two-phase approach: first, surface counterexamples that demonstrate the bug on unfixed code, then verify the fix works correctly and preserves existing behavior.

### Exploratory Bug Condition Checking

**Goal**: Surface counterexamples that demonstrate the bug BEFORE implementing the fix. Confirm that hardcoded formula produces misaligned annotations.

**Test Plan**: Capture section screenshots with the UNFIXED code and manually inspect annotation positions. Compare numbered circle positions to actual field positions in the screenshot. Measure pixel offsets to quantify misalignment.

**Test Cases**:
1. **Varying Field Heights Test**: Section with textarea (80px), input (32px), select (32px) - circles should be misaligned by 50-200px (will fail on unfixed code)
2. **Multi-Column Layout Test**: Section with 2-column form (4 fields left, 4 fields right) - circles 5-8 should be horizontally misaligned by ~600px (will fail on unfixed code)
3. **Sparse Layout Test**: Section with fields clustered at top 40% and whitespace at bottom - circles 4-6 should point to empty space (will fail on unfixed code)
4. **Single Field Test**: Section with 1 field at top - circle should be misaligned by ~400px vertically (will fail on unfixed code)

**Expected Counterexamples**:
- Numbered circles positioned at mathematically even intervals (y = h/4, h/2, 3h/4) instead of actual field centers
- Horizontal misalignment for multi-column layouts (all circles in left column)
- Circles pointing to whitespace or non-field content

### Fix Checking

**Goal**: Verify that for all inputs where the bug condition holds, the fixed function produces the expected behavior.

**Pseudocode:**
```
FOR ALL section_screenshot WHERE len(items) > 0 DO
  field_bboxes := browser_driver.find_field_bboxes(section_selector, items)
  annotate_section_fixed(img_path, items, field_bboxes)
  
  FOR EACH i IN range(len(items)) DO
    circle_position := get_circle_center(img_path, i)
    field_center := (field_bboxes[i].x + field_bboxes[i].width/2, 
                     field_bboxes[i].y + field_bboxes[i].height/2)
    
    ASSERT distance(circle_position, field_center) < 50px  // tolerance for offset
  END FOR
END FOR
```

### Preservation Checking

**Goal**: Verify that for all inputs where the bug condition does NOT hold, the fixed function produces the same result as the original function.

**Pseudocode:**
```
FOR ALL capture_operation WHERE NOT involves_section_field_annotation DO
  result_original := execute_operation_original()
  result_fixed := execute_operation_fixed()
  ASSERT result_original == result_fixed
END FOR
```

**Testing Approach**: Property-based testing is recommended for preservation checking because:
- It generates many test cases automatically across the input domain
- It catches edge cases that manual unit tests might miss
- It provides strong guarantees that behavior is unchanged for all non-buggy inputs

**Test Plan**: Run full capture pipeline on UNFIXED code for multiple screens, record outputs (S0 images, section images without field annotation, XLSX structure). Then run on FIXED code and verify outputs are identical for non-field-annotation operations.

**Test Cases**:
1. **S0 Overview Preservation**: Capture S0 with section bboxes on unfixed code, verify fixed code produces identical S0 annotation (same bbox positions, colors, labels)
2. **Screenshot Capture Preservation**: Capture sections without annotation (`--no-annotate`), verify fixed code produces identical raw screenshots
3. **Pipeline Flow Preservation**: Run full pipeline (login, navigate, setup, capture), verify fixed code executes same steps in same order with same results
4. **XLSX Embedding Preservation**: Generate XLSX with unfixed code, verify fixed code produces identical sheet structure, image positions, and anchors

### Unit Tests

- Test `find_field_bboxes()` with various field types (input, textarea, select, button)
- Test fuzzy matching for field names (exact match, partial match, no match)
- Test `_collect_field_bboxes()` with sections containing 0, 1, 5, 20 fields
- Test `annotate_section()` with field_bboxes provided vs None (fallback)
- Test circle positioning for fields at various positions (top, middle, bottom, left, right)
- Test edge cases: field bbox extends beyond image bounds, overlapping fields, hidden fields

### Property-Based Tests

- Generate random section layouts with varying field counts, positions, and sizes - verify circles align with field centers within tolerance
- Generate random field name lists and DOM structures - verify fuzzy matching finds correct fields or returns None
- Generate random image dimensions and field bboxes - verify circles stay within image bounds
- Test preservation: generate random capture operations (S0, S1-SN, with/without annotation) - verify non-field-annotation operations produce identical results

### Integration Tests

- Test full capture pipeline for 3-5 real screens with varying layouts (single-column, multi-column, table, mixed)
- Verify numbered circles align with actual field positions in generated screenshots (visual inspection + automated pixel distance check)
- Verify S0 overview annotation remains unchanged (compare with baseline)
- Verify XLSX output structure and image embedding remains unchanged (compare with baseline)
- Test fallback behavior: remove field selectors from DOM, verify graceful degradation to hardcoded formula with warning logs
