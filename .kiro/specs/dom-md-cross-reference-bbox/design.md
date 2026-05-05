# DOM-MD Cross-Reference BBox Bugfix Design

## Overview

The current implementation uses hardcoded CSS selectors to locate section bounding boxes, which often match wrong elements or return fake dimensions. This fix implements a DOM scanning approach that cross-references section names from the MD specification with visible text content in the DOM using fuzzy matching. The system will scan potential section containers, extract their text, perform fuzzy matching against MD section names, and return accurate bounding box coordinates. The existing CSS selector approach remains as a fallback when fuzzy matching fails.

## Glossary

- **Bug_Condition (C)**: The condition that triggers the bug - when CSS selectors from `_SELECTOR_MAP` match wrong elements or fail to find the actual section containers
- **Property (P)**: The desired behavior when section bbox detection occurs - accurate bounding box coordinates should be returned based on text content matching
- **Preservation**: Existing capture flow, fallback behavior, and annotation logic that must remain unchanged by the fix
- **`find_section_bbox()`**: The method in `browser_driver.py` that queries DOM elements and returns bounding box coordinates
- **`_build_scroll_selector()`**: The method in `md_section_reader.py` that maps section names to CSS selectors via keyword matching
- **`_collect_section_bboxes()`**: The method in `orchestrator.py` that collects bounding boxes for all sections before capture
- **Fuzzy Matching**: Text similarity comparison using a library like `rapidfuzz` to find the best match between MD section names and DOM text content
- **Confidence Threshold**: Minimum similarity score (e.g., 70%) required to accept a fuzzy match as valid

## Bug Details

### Bug Condition

The bug manifests when the system attempts to locate section bounding boxes using generic CSS selectors that match multiple elements or wrong elements in the DOM. The `_build_scroll_selector()` function returns a hardcoded selector based on keyword matching (e.g., "検索" → ".ant-collapse"), but this selector may match the first occurrence of that element type rather than the specific section referenced in the MD specification.

**Formal Specification:**
```
FUNCTION isBugCondition(input)
  INPUT: input of type { section_name: str, css_selector: str, dom_state: DOMTree }
  OUTPUT: boolean
  
  RETURN css_selector IN _SELECTOR_MAP.values()
         AND (querySelector(css_selector).length > 1 
              OR querySelector(css_selector).textContent NOT CONTAINS section_name
              OR querySelector(css_selector) IS NOT actual_section_container)
         AND bbox_returned HAS fake_dimensions
END FUNCTION
```

### Examples

- **Search Section Mismatch**: MD section "1.4.1 検索条件エリア" maps to ".ant-collapse", but the page has multiple collapse panels, and the first one is not the search section → bbox coordinates point to wrong element
- **Form Section Mismatch**: MD section "1.4.3 編集フォーム" maps to "form.ant-form", but the page has a hidden form element before the visible edit form → bbox coordinates are for the hidden form
- **Grid Section Correct**: MD section "1.4.2 一覧" maps to ".MuiDataGrid-root", and there's only one grid on the page → bbox coordinates are correct (edge case where current approach works)
- **No Selector Match**: MD section "1.4.4 配車詳細" has no keyword match in `_SELECTOR_MAP` → returns None, fallback to scroll-based viewport capture

## Expected Behavior

### Preservation Requirements

**Unchanged Behaviors:**
- S0 overview capture must continue to use full-page screenshot without section-specific bbox detection
- CSS selector fallback from `_SELECTOR_MAP` must continue to work when fuzzy matching fails or returns low confidence
- Element selection by largest area must continue when multiple elements match a selector
- Retry logic with MAX_RETRIES must continue for failed captures
- Annotation color palette and circle positioning must remain unchanged
- Setup flow execution (manual override and auto-inferred) must remain unchanged
- Section capture order (S1..SN before S0) must remain unchanged

**Scope:**
All inputs that do NOT involve section bbox detection should be completely unaffected by this fix. This includes:
- Full-page overview screenshots (S0)
- Setup flow execution and data population
- Screenshot retry logic and error handling
- Annotation drawing logic (colors, circle placement, text rendering)
- MD parsing and section extraction logic

## Hypothesized Root Cause

Based on the bug description, the most likely issues are:

1. **Generic CSS Selectors**: The `_SELECTOR_MAP` uses broad selectors like ".ant-collapse" or "form.ant-form" that match multiple elements or the wrong element
   - The system picks the first match or largest area, which may not be the section referenced in the MD
   - No validation that the matched element actually corresponds to the MD section name

2. **No Text Content Validation**: The current approach does not verify that the matched element's text content relates to the section name from the MD specification
   - A form element might be matched even if it's for a different section or hidden

3. **Keyword Matching Limitations**: The `_build_scroll_selector()` function uses simple keyword matching ("検索" → ".ant-collapse") which is too coarse-grained
   - Multiple sections may contain the same keyword (e.g., two search panels)
   - Section names with no matching keywords return None, causing fallback to viewport capture

4. **DOM Structure Assumptions**: The code assumes a specific DOM structure where the first or largest element of a type is the target section
   - Real applications may have nested forms, multiple grids, or dynamically loaded sections

## Correctness Properties

Property 1: Bug Condition - Accurate BBox via Text Matching

_For any_ section capture plan where the section name can be fuzzy-matched to a DOM element's text content with confidence ≥ threshold, the fixed bbox detection SHALL return the bounding box coordinates of that matched element, ensuring accurate section identification and capture.

**Validates: Requirements 2.1, 2.2, 2.3, 2.4, 2.6, 2.7**

Property 2: Preservation - Fallback and Existing Behavior

_For any_ section capture plan where fuzzy matching fails (confidence < threshold or no match found), the fixed bbox detection SHALL produce the same result as the original CSS selector approach from `_SELECTOR_MAP`, preserving the existing fallback behavior and ensuring no regressions in edge cases.

**Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7**

## Fix Implementation

### Changes Required

Assuming our root cause analysis is correct:

**File**: `v8_md_to_xlsx/capturer/browser_driver.py`

**Function**: Add new method `find_section_by_text()`

**Specific Changes**:
1. **Add Fuzzy Matching Method**: Create `find_section_by_text(section_name: str, confidence_threshold: float = 0.7) -> Optional[dict]`
   - Query all potential section containers: `div[class*='section'], div[class*='panel'], div[class*='area'], section, article, main > div`
   - Extract visible text content from each element using `innerText` or `textContent`
   - Use `rapidfuzz.fuzz.partial_ratio()` to compute similarity between section_name and element text
   - Return bbox of element with highest similarity score if score ≥ threshold
   - Return None if no match meets threshold

2. **Update `find_section_bbox()` Signature**: Modify to accept optional `section_name` parameter
   - If `section_name` is provided, try `find_section_by_text()` first
   - If text-based match succeeds, return that bbox
   - Otherwise, fall back to existing CSS selector logic
   - Add logging to indicate which method was used

**File**: `v8_md_to_xlsx/capturer/md_section_reader.py`

**Function**: `_build_scroll_selector()` or `SectionCapturePlan` model

**Specific Changes**:
3. **Pass Section Name to Orchestrator**: Modify `SectionCapturePlan` to include a `section_text` field
   - Extract clean section name from MD heading (e.g., "1.4.1 検索条件エリア" → "検索条件エリア")
   - Store in `section_text` field for use in text-based matching
   - Keep existing `scroll_selector` field for fallback

**File**: `v8_md_to_xlsx/capturer/orchestrator.py`

**Function**: `_collect_section_bboxes()`

**Specific Changes**:
4. **Use Text-Based Matching**: Update bbox collection to pass section name to browser driver
   - Call `browser_driver.find_section_bbox(plan.scroll_selector, section_name=plan.section_text)`
   - Browser driver will try text matching first, then fall back to CSS selector
   - Log which method was used for each section (fuzzy match vs CSS selector)

5. **Add Dependency**: Add `rapidfuzz` to project dependencies
   - Update `pyproject.toml` or `requirements.txt` to include `rapidfuzz>=3.0.0`
   - Import in `browser_driver.py`: `from rapidfuzz import fuzz`

## Testing Strategy

### Validation Approach

The testing strategy follows a two-phase approach: first, surface counterexamples that demonstrate the bug on unfixed code by capturing sections with fake bbox dimensions, then verify the fix works correctly by comparing bbox coordinates and image dimensions before/after the fix, and ensure existing behavior is preserved for edge cases.

### Exploratory Bug Condition Checking

**Goal**: Surface counterexamples that demonstrate the bug BEFORE implementing the fix. Confirm or refute the root cause analysis. If we refute, we will need to re-hypothesize.

**Test Plan**: Write tests that capture sections using the current CSS selector approach and inspect the returned bbox coordinates and resulting image dimensions. Run these tests on the UNFIXED code to observe fake dimensions (e.g., 1200x120) and suspiciously small file sizes (e.g., 761 bytes).

**Test Cases**:
1. **Multi-Collapse Page Test**: Create a page with multiple `.ant-collapse` elements, capture "検索条件エリア" section (will fail on unfixed code - matches wrong collapse panel)
2. **Hidden Form Test**: Create a page with a hidden form before the visible edit form, capture "編集フォーム" section (will fail on unfixed code - matches hidden form)
3. **Single Grid Test**: Create a page with one `.MuiDataGrid-root`, capture "一覧" section (may succeed on unfixed code - only one grid present)
4. **No Keyword Match Test**: Create a section with name "配車詳細" that has no keyword in `_SELECTOR_MAP`, capture section (will fail on unfixed code - returns None, uses viewport capture)

**Expected Counterexamples**:
- Bbox coordinates point to wrong elements (first match instead of correct section)
- Image dimensions are fake/placeholder values (1200x120) with small file sizes
- Possible causes: generic CSS selectors, no text validation, keyword matching limitations

### Fix Checking

**Goal**: Verify that for all inputs where the bug condition holds, the fixed function produces the expected behavior.

**Pseudocode:**
```
FOR ALL section_plan WHERE isBugCondition(section_plan) DO
  bbox := find_section_bbox_fixed(section_plan.scroll_selector, section_plan.section_text)
  ASSERT bbox.coordinates ARE accurate (match actual DOM element)
  ASSERT bbox.dimensions ARE real (not fake placeholder values)
  ASSERT captured_image.file_size > 1000 bytes
  ASSERT captured_image.dimensions MATCH bbox.dimensions (within padding)
END FOR
```

### Preservation Checking

**Goal**: Verify that for all inputs where the bug condition does NOT hold, the fixed function produces the same result as the original function.

**Pseudocode:**
```
FOR ALL section_plan WHERE NOT isBugCondition(section_plan) DO
  bbox_original := find_section_bbox_original(section_plan.scroll_selector)
  bbox_fixed := find_section_bbox_fixed(section_plan.scroll_selector, section_plan.section_text)
  ASSERT bbox_original = bbox_fixed
END FOR
```

**Testing Approach**: Property-based testing is recommended for preservation checking because:
- It generates many test cases automatically across the input domain
- It catches edge cases that manual unit tests might miss
- It provides strong guarantees that behavior is unchanged for all non-buggy inputs

**Test Plan**: Observe behavior on UNFIXED code first for S0 overview capture, CSS selector fallback, and edge cases, then write property-based tests capturing that behavior.

**Test Cases**:
1. **S0 Overview Preservation**: Observe that full-page screenshot works correctly on unfixed code, then write test to verify this continues after fix (no section_name passed)
2. **CSS Fallback Preservation**: Observe that sections with low fuzzy match confidence fall back to CSS selector on fixed code, then verify same bbox as unfixed code
3. **Largest Area Selection Preservation**: Observe that when CSS selector matches multiple elements, largest area is selected on unfixed code, then verify this continues after fix
4. **Retry Logic Preservation**: Observe that failed captures retry MAX_RETRIES times on unfixed code, then verify this continues after fix

### Unit Tests

- Test `find_section_by_text()` with various section names and DOM structures
- Test fuzzy matching with different confidence thresholds (0.5, 0.7, 0.9)
- Test edge cases (empty section name, no DOM elements, all elements below threshold)
- Test that `find_section_bbox()` tries text matching first, then falls back to CSS selector
- Test that logging indicates which method was used (fuzzy match vs CSS selector)

### Property-Based Tests

- Generate random section names and DOM structures, verify fuzzy matching returns highest-scoring element
- Generate random confidence thresholds, verify fallback occurs when no match meets threshold
- Generate random CSS selectors and section names, verify preservation of existing behavior when text matching fails
- Test across many screen configurations that bbox coordinates are within page bounds and have positive dimensions

### Integration Tests

- Test full capture flow with real MD files and browser pages
- Test that section images have accurate dimensions matching DOM elements
- Test that annotations are placed at correct coordinates on section images
- Test that S0 overview is captured last with all sections visible
- Test that setup flows execute correctly before bbox detection
- Test that failed sections are marked and remaining sections continue
