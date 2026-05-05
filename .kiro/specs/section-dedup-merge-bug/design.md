# Section Dedup Merge Bug - Bugfix Design

## Overview

This bugfix addresses inconsistent cell merging behavior in table sections when the number of entries exceeds SEED_ROWS (3). The bug manifests in multiple sheets (項目制御仕様/control, 項目移送一覧/transfer, イベント一覧/events, バリデーション仕様/validation) where section columns fail to merge properly for rows beyond the first 3 entries.

The root cause is in the deduplication logic within `write_table_section` function in `_table_section_helper.py`. The logic incorrectly assumes that the first entry of each section can write `None` to the section field because the template has a pre-filled value. This assumption breaks when more than SEED_ROWS entries are inserted, as newly inserted rows don't inherit the template's pre-merged section values, resulting in blank section cells with no merging.

The fix ensures that the first entry of each section always writes the actual section value (not `None`), regardless of whether the row is within or beyond SEED_ROWS.

## Glossary

- **Bug_Condition (C)**: The condition that triggers the bug - when a section has more than SEED_ROWS (3) entries and the first entry of that section writes `None` to an inserted row's section field
- **Property (P)**: The desired behavior - first entry of each section must write the actual section value to enable proper cell merging
- **Preservation**: Existing deduplication behavior for subsequent entries (writing `None`) and correct merging for sections with ≤ SEED_ROWS entries must remain unchanged
- **SEED_ROWS**: Constant value of 3 representing the number of placeholder rows in the template
- **dedup_section_field**: The field name (e.g., "section") used for deduplication logic in table sections
- **write_table_section**: The function in `_table_section_helper.py` that writes table entries with section deduplication
- **insert_rows_safe**: Function that inserts rows beyond SEED_ROWS while preserving merged cell ranges
- **Section**: A logical grouping of entries identified by a common section value (e.g., "入力項目", "出力項目")

## Bug Details

### Bug Condition

The bug manifests when a section has more than 3 entries (> SEED_ROWS) and the deduplication logic writes `None` to the section field for the first entry of that section. The `write_table_section` function incorrectly assumes the first entry can always write `None` because the template has a pre-filled value, but this breaks for rows inserted beyond SEED_ROWS which don't inherit the template's pre-merged section values.

**Formal Specification:**
```
FUNCTION isBugCondition(input)
  INPUT: input of type TableSectionInput
    - entries: list of entry objects
    - dedup_section_field: string (field name for section)
    - start_row: int (starting row index)
  OUTPUT: boolean
  
  RETURN len(input.entries) > SEED_ROWS
         AND input.dedup_section_field IS NOT None
         AND isFirstEntryOfSection(input.entries[0], input.dedup_section_field)
         AND firstEntryRowIndex(input.entries[0]) >= (input.start_row + SEED_ROWS)
         AND sectionFieldValue(input.entries[0]) == None
END FUNCTION
```

### Examples

- **Example 1 (Bug)**: Control sheet with 5 entries in "入力項目" section
  - Expected: Row 1 shows "入力項目", rows 2-5 are merged with row 1
  - Actual: Row 1 is blank (None written), rows 2-5 are not merged, section label missing

- **Example 2 (Bug)**: Transfer sheet with 4 entries in "出力項目" section
  - Expected: Row 1 shows "出力項目", rows 2-4 are merged with row 1
  - Actual: Row 1 is blank (None written), rows 2-4 are not merged, section label missing

- **Example 3 (Correct)**: Events sheet with 2 entries in "画面イベント" section
  - Expected: Row 1 shows "画面イベント", row 2 is merged with row 1
  - Actual: Row 1 shows "画面イベント", row 2 is merged with row 1 (works because ≤ SEED_ROWS)

- **Edge Case**: Section with exactly 3 entries (= SEED_ROWS)
  - Expected: Row 1 shows section value, rows 2-3 are merged with row 1
  - Actual: Works correctly (boundary case at SEED_ROWS threshold)

## Expected Behavior

### Preservation Requirements

**Unchanged Behaviors:**
- Sections with 3 or fewer entries (≤ SEED_ROWS) must continue to produce correct cell merging
- Subsequent entries in the same section must continue to write `None` for deduplication
- Section changes (new section value) must continue to write the new section value to mark boundaries
- Entries without dedup_section_field must continue to write all values without deduplication
- Placeholder row clearing must continue to work correctly to prevent placeholder leaks
- Row style cloning from template must continue to use the template_row parameter correctly

**Scope:**
All inputs that do NOT involve the first entry of a section with > SEED_ROWS entries should be completely unaffected by this fix. This includes:
- Subsequent entries within the same section (should continue writing `None`)
- Sections with ≤ SEED_ROWS entries (should continue working as before)
- Tables without dedup_section_field specified (should continue without deduplication)
- All other sheet writing logic (cover, layout, revision, item_list, etc.)

## Hypothesized Root Cause

Based on the bug description and code analysis, the root cause is:

1. **Incorrect First Entry Logic**: The deduplication logic uses `_is_first_entry[0]` flag to determine if this is the first entry across ALL entries, not the first entry of each section
   - The flag is set to `True` initially and then set to `False` after the first entry
   - This causes the first entry to write `None` regardless of whether it's within or beyond SEED_ROWS
   - For rows ≤ SEED_ROWS, this works because the template has pre-filled section values
   - For rows > SEED_ROWS, this fails because inserted rows are blank and `None` leaves them blank

2. **Missing Section Boundary Detection**: The logic doesn't properly detect when a new section starts
   - It only checks if `cur == _last_section_val[0]` to detect section changes
   - But for the very first entry, it writes `None` instead of the actual section value
   - This means the first section never gets its label written for rows > SEED_ROWS

3. **Template Dependency**: The logic relies on template pre-filled values for rows ≤ SEED_ROWS
   - This creates inconsistent behavior between rows within and beyond SEED_ROWS
   - The fix should make behavior consistent regardless of row position

## Correctness Properties

Property 1: Bug Condition - First Entry Section Value

_For any_ table section input where the first entry of a section is at row index >= (start_row + SEED_ROWS) and dedup_section_field is specified, the fixed write_table_section function SHALL write the actual section value (not None) to the section field, enabling proper cell merging for all entries in that section.

**Validates: Requirements 2.1, 2.2, 2.4, 2.5**

Property 2: Preservation - Subsequent Entry Deduplication

_For any_ table section input where an entry is NOT the first entry of its section, the fixed write_table_section function SHALL produce exactly the same behavior as the original function, writing None to the section field for deduplication and preserving the existing merging behavior.

**Validates: Requirements 3.1, 3.3, 3.4**

## Fix Implementation

### Changes Required

Assuming our root cause analysis is correct:

**File**: `v8_md_to_xlsx/injector/sheet_writers/_table_section_helper.py`

**Function**: `write_table_section`

**Specific Changes**:
1. **Replace Global First Entry Flag**: Remove the `_is_first_entry` flag that tracks the first entry across all entries
   - Current: `_is_first_entry[0]` is set to `False` after the first entry, causing all subsequent first entries of new sections to be treated as non-first
   - Fixed: Track whether the current entry is the first entry of its specific section

2. **Implement Per-Section First Entry Detection**: Modify the deduplication logic to detect the first entry of each section
   - Check if `cur != _last_section_val[0]` to detect section boundaries
   - For the first entry of each section, write the actual section value (not `None`)
   - For subsequent entries in the same section, write `None` for deduplication

3. **Remove Template Dependency**: Ensure the logic works consistently for all row positions
   - Don't rely on template pre-filled values for rows ≤ SEED_ROWS
   - Always write the actual section value for the first entry of each section
   - This makes behavior consistent regardless of whether rows are within or beyond SEED_ROWS

4. **Simplify Logic**: The fixed logic should be:
   ```python
   if dedup_section_field and dedup_section_field in row_values:
       cur = row_values[dedup_section_field]
       if cur != _last_section_val[0]:
           # First entry of this section - write actual value
           _last_section_val[0] = cur
       else:
           # Subsequent entry in same section - write None for dedup
           row_values = {**row_values, dedup_section_field: None}
   ```

5. **Remove Sentinel Initialization**: The `_last_section_val` should be initialized to `None` instead of `object()` sentinel
   - This makes the first section's first entry correctly detected as a section change
   - Simplifies the logic and removes the need for the `_is_first_entry` flag

## Testing Strategy

### Validation Approach

The testing strategy follows a two-phase approach: first, surface counterexamples that demonstrate the bug on unfixed code, then verify the fix works correctly and preserves existing behavior.

### Exploratory Bug Condition Checking

**Goal**: Surface counterexamples that demonstrate the bug BEFORE implementing the fix. Confirm or refute the root cause analysis. If we refute, we will need to re-hypothesize.

**Test Plan**: Write property-based tests that generate table section inputs with varying numbers of entries (including > SEED_ROWS) and verify that the first entry of each section has the actual section value written (not None). Run these tests on the UNFIXED code to observe failures and understand the root cause.

**Test Cases**:
1. **Single Section > SEED_ROWS**: Generate a section with 4-10 entries, verify first entry has section value (will fail on unfixed code)
2. **Multiple Sections > SEED_ROWS**: Generate 2-3 sections each with 4-6 entries, verify each section's first entry has section value (will fail on unfixed code)
3. **Mixed Section Sizes**: Generate sections with varying sizes (some ≤ SEED_ROWS, some > SEED_ROWS), verify all first entries have section values (will partially fail on unfixed code)
4. **Edge Case - Exactly SEED_ROWS**: Generate a section with exactly 3 entries, verify first entry has section value (should pass on unfixed code)

**Expected Counterexamples**:
- First entry of sections with > SEED_ROWS entries will have `None` written to section field
- Possible causes: `_is_first_entry` flag incorrectly set to `False` after first entry, preventing subsequent sections from writing their values

### Fix Checking

**Goal**: Verify that for all inputs where the bug condition holds, the fixed function produces the expected behavior.

**Pseudocode:**
```
FOR ALL input WHERE isBugCondition(input) DO
  result := write_table_section_fixed(input)
  ASSERT firstEntrySectionValue(result) == expectedSectionValue(input)
  ASSERT allSubsequentEntriesHaveNone(result)
END FOR
```

### Preservation Checking

**Goal**: Verify that for all inputs where the bug condition does NOT hold, the fixed function produces the same result as the original function.

**Pseudocode:**
```
FOR ALL input WHERE NOT isBugCondition(input) DO
  ASSERT write_table_section_original(input) = write_table_section_fixed(input)
END FOR
```

**Testing Approach**: Property-based testing is recommended for preservation checking because:
- It generates many test cases automatically across the input domain
- It catches edge cases that manual unit tests might miss
- It provides strong guarantees that behavior is unchanged for all non-buggy inputs

**Test Plan**: Observe behavior on UNFIXED code first for sections with ≤ SEED_ROWS entries and subsequent entries in sections, then write property-based tests capturing that behavior.

**Test Cases**:
1. **Small Sections Preservation**: Generate sections with 1-3 entries, verify behavior is identical before and after fix
2. **Subsequent Entry Preservation**: Generate sections with varying sizes, verify all non-first entries write `None` before and after fix
3. **No Dedup Field Preservation**: Generate inputs without dedup_section_field, verify behavior is identical before and after fix
4. **Section Change Preservation**: Generate multiple sections, verify section boundaries are detected correctly before and after fix

### Unit Tests

- Test single section with 4 entries (> SEED_ROWS) - verify first entry has section value
- Test multiple sections with varying sizes - verify each first entry has section value
- Test section with exactly SEED_ROWS entries - verify first entry has section value
- Test subsequent entries in same section - verify they write `None` for deduplication
- Test entries without dedup_section_field - verify no deduplication logic applied

### Property-Based Tests

- Generate random table section inputs with 1-20 entries per section
- Generate random number of sections (1-5) with varying entry counts
- Verify first entry of each section always has actual section value (not `None`)
- Verify subsequent entries in same section always have `None` for deduplication
- Verify sections with ≤ SEED_ROWS entries produce same behavior before and after fix
- Test edge cases: empty entries list, single entry, exactly SEED_ROWS entries

### Integration Tests

- Test full control sheet writing with multiple sections and > SEED_ROWS entries
- Test full transfer sheet writing with multiple sections and > SEED_ROWS entries
- Test full events sheet writing with multiple sections and > SEED_ROWS entries
- Test full validation sheet writing with multiple sections and > SEED_ROWS entries
- Verify cell merging is correct in all sheets after fix
- Verify no placeholder leaks occur after fix
- Verify template row style cloning still works correctly
