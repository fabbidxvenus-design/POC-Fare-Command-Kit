# Horizontal Merge Conflict Fix - Bugfix Design

## Overview

This bugfix addresses the issue where horizontal cell merges (E:G, H:R, S:V, etc.) are not being cloned to data rows in 4 sheets (Control, Transfer, Events, Validation). The root cause is that vertical merge for the 区分 (section) column (A:D) conflicts with horizontal merges - Excel/openpyxl automatically unmerges overlapping ranges. The fix removes vertical merge logic for the section column while maintaining section deduplication (writing the value for the first entry, None for subsequent entries in the same section).

## Glossary

- **Bug_Condition (C)**: The condition that triggers the bug - when vertical merge is applied to section column (A:D), it conflicts with horizontal merges in the same rows
- **Property (P)**: The desired behavior - horizontal merges should be cloned from template row to all data rows
- **Preservation**: Section deduplication logic (write value for first entry, None for subsequent) must remain unchanged
- **write_table_section**: The function in `_table_section_helper.py` that writes data rows and applies merge logic
- **clone_row_styles**: The function in `cell_style_cloner.py` that clones cell styles and merge patterns from template row to data rows
- **section_merge_end_col**: Parameter that triggers vertical merge logic for section column (currently "D" for Control sheet)

## Bug Details

### Bug Condition

The bug manifests when writing data to Control sheet with multiple entries where the section field has duplicate values. The `write_table_section` function applies vertical merge to the section column (A:D) after cloning horizontal merges from the template row. This causes openpyxl to automatically unmerge all horizontal merges in the affected rows because Excel does not allow overlapping merged ranges.

**Formal Specification:**
```
FUNCTION isBugCondition(input)
  INPUT: input of type SheetWriteOperation
  OUTPUT: boolean
  
  RETURN input.sheet IN ['項目制御仕様', '項目移送一覧', 'イベント一覧', 'バリデーション仕様']
         AND input.entries.length > 0
         AND horizontalMergesExistInTemplate(input.template_row)
         AND NOT horizontalMergesClonedToDataRows(input.data_rows)
END FUNCTION
```

### Examples

- **Control Sheet (項目制御仕様)**: Template row 10 has 7 horizontal merges (A:D, E:G, H:R, S:V, W:Z, AA:AD, AE:BE). When writing 5 entries with section deduplication, rows 11-14 should have the same 7 merges, but they have 0 merges.
- **Transfer Sheet (項目移送一覧)**: Template row 9 has horizontal merges. When writing 10 entries, rows 10-18 should have merges cloned from row 9, but they have 0 merges.
- **Events Sheet (イベント一覧)**: Template row 8 has horizontal merges. When writing 8 entries, rows 9-15 should have merges cloned from row 8, but they have 0 merges.
- **Validation Sheet (バリデーション仕様)**: Template row 10 has horizontal merges. When writing 12 entries, rows 11-21 should have merges cloned from row 10, but they have 0 merges.

## Expected Behavior

### Preservation Requirements

**Unchanged Behaviors:**
- Section deduplication logic must continue to work: write actual section value for first entry of each section, None for subsequent entries
- Cell style cloning (font, fill, border, alignment, number_format) must continue to work
- Row insertion logic (insert_rows_safe) must continue to preserve template row merges
- Placeholder clearing logic must continue to prevent phase-07 leak errors

**Scope:**
All inputs that do NOT involve the 4 affected sheets should be completely unaffected by this fix. This includes:
- Other sheets (Cover, Common Header, Item List, Layout, Revision)
- Section deduplication behavior (write value vs None)
- Cell style cloning (non-merge attributes)

## Hypothesized Root Cause

Based on the bug description and code analysis, the root cause is:

1. **Merge Conflict in openpyxl**: Excel does not allow overlapping merged ranges. When `ws.merge_cells("A10:D12")` is called (vertical merge), openpyxl automatically unmerges any existing horizontal merges in rows 10-12 that overlap with columns A:D.

2. **Vertical Merge Applied After Horizontal Clone**: The `write_table_section` function clones horizontal merges from template row to data rows, then applies vertical merge for section column. The vertical merge operation triggers openpyxl to unmerge ALL horizontal merges in the affected rows (not just A:D).

3. **Section Merge Logic in Control Writer**: Only the Control sheet passes `section_merge_end_col="D"` parameter, which triggers vertical merge logic. However, the merge conflict affects all 4 sheets because the horizontal merge cloning is not working correctly in the pipeline.

4. **Skip Columns Logic Not Effective**: The current code attempts to skip cloning merges for columns A:D using `skip_cols_range` parameter, but this does not prevent the vertical merge from unmerging OTHER horizontal merges (E:G, H:R, etc.).

## Correctness Properties

Property 1: Bug Condition - Horizontal Merges Cloned to Data Rows

_For any_ sheet write operation where the template row contains horizontal merges and multiple data entries are written, the fixed write_table_section function SHALL clone all horizontal merges from the template row to every data row, ensuring that each data row has the same merge pattern as the template row.

**Validates: Requirements 2.1, 2.2, 2.3, 2.4**

Property 2: Preservation - Section Deduplication Without Vertical Merge

_For any_ sheet write operation where section deduplication is enabled (Control sheet), the fixed write_table_section function SHALL write the actual section value for the first entry of each section and None for subsequent entries in the same section, WITHOUT applying vertical merge to the section column, preserving the deduplication behavior while avoiding merge conflicts.

**Validates: Requirements 2.5, 3.1, 3.5**

## Fix Implementation

### Changes Required

Assuming our root cause analysis is correct:

**File**: `v8_md_to_xlsx/injector/sheet_writers/_table_section_helper.py`

**Function**: `write_table_section`

**Specific Changes**:
1. **Remove Vertical Merge Logic**: Remove all code that applies vertical merge to section column (A:D)
   - Remove section boundary tracking (`_section_start_row`)
   - Remove merge application after each section boundary
   - Remove final merge application after loop
   - Remove unmerge logic before vertical merge

2. **Remove Skip Columns Logic**: Remove `skip_cols_range` parameter and related logic
   - Remove parameter from function signature
   - Remove parameter passing to `write_row` function
   - This logic is no longer needed since we're not applying vertical merge

3. **Keep Section Deduplication**: Maintain existing logic that writes actual value for first entry, None for subsequent
   - Keep `_last_section_val` tracking
   - Keep conditional logic: `if cur != _last_section_val[0]`
   - Keep row_values update: `row_values = {**row_values, dedup_section_field: None}`

**File**: `v8_md_to_xlsx/injector/row_writer.py`

**Function**: `write_row`

**Specific Changes**:
1. **Remove Skip Columns Parameter**: Remove `skip_cols_range` parameter from function signature
2. **Remove Skip Columns Logic**: Remove parameter passing to `clone_row_styles`

**File**: `v8_md_to_xlsx/injector/cell_style_cloner.py`

**Function**: `clone_row_styles`

**Specific Changes**:
1. **Remove Skip Columns Parameter**: Remove `skip_cols_range` parameter from function signature
2. **Remove Skip Columns Logic**: Remove conditional check that skips merges overlapping with skip range

**File**: `v8_md_to_xlsx/injector/sheet_writers/control_writer.py`

**Function**: `write_control`

**Specific Changes**:
1. **Remove Section Merge Parameter**: Remove `section_merge_end_col="D"` parameter from `write_table_section` call
2. **Keep Section Dedup Parameter**: Keep `dedup_section_field="section"` parameter to maintain deduplication behavior

## Testing Strategy

### Validation Approach

The testing strategy follows a two-phase approach: first, surface counterexamples that demonstrate the bug on unfixed code, then verify the fix works correctly and preserves existing behavior.

### Exploratory Bug Condition Checking

**Goal**: Surface counterexamples that demonstrate the bug BEFORE implementing the fix. Confirm or refute the root cause analysis. If we refute, we will need to re-hypothesize.

**Test Plan**: Write tests that generate output XLSX files with multiple entries for each affected sheet, then inspect the merged_cells property to verify that horizontal merges are missing in data rows. Run these tests on the UNFIXED code to observe failures and understand the root cause.

**Test Cases**:
1. **Control Sheet Merge Test**: Write 5 entries to Control sheet, inspect rows 10-14 for horizontal merges (will fail on unfixed code - 0 merges in rows 11-14)
2. **Transfer Sheet Merge Test**: Write 10 entries to Transfer sheet, inspect rows 9-18 for horizontal merges (will fail on unfixed code - 0 merges in rows 10-18)
3. **Events Sheet Merge Test**: Write 8 entries to Events sheet, inspect rows 8-15 for horizontal merges (will fail on unfixed code - 0 merges in rows 9-15)
4. **Validation Sheet Merge Test**: Write 12 entries to Validation sheet, inspect rows 10-21 for horizontal merges (will fail on unfixed code - 0 merges in rows 11-21)

**Expected Counterexamples**:
- Template row has N horizontal merges (e.g., 7 for Control sheet)
- Data rows have 0 horizontal merges
- Possible causes: vertical merge conflict, merge cloning not working, post-processing step that removes merges

### Fix Checking

**Goal**: Verify that for all inputs where the bug condition holds, the fixed function produces the expected behavior.

**Pseudocode:**
```
FOR ALL sheet_operation WHERE isBugCondition(sheet_operation) DO
  result := write_table_section_fixed(sheet_operation)
  ASSERT allDataRowsHaveHorizontalMerges(result)
  ASSERT horizontalMergesMatchTemplate(result)
END FOR
```

### Preservation Checking

**Goal**: Verify that for all inputs where the bug condition does NOT hold, the fixed function produces the same result as the original function.

**Pseudocode:**
```
FOR ALL sheet_operation WHERE NOT isBugCondition(sheet_operation) DO
  ASSERT write_table_section_original(sheet_operation) = write_table_section_fixed(sheet_operation)
END FOR
```

**Testing Approach**: Property-based testing is recommended for preservation checking because:
- It generates many test cases automatically across the input domain
- It catches edge cases that manual unit tests might miss
- It provides strong guarantees that behavior is unchanged for all non-buggy inputs

**Test Plan**: Observe behavior on UNFIXED code first for section deduplication and cell style cloning, then write property-based tests capturing that behavior.

**Test Cases**:
1. **Section Deduplication Preservation**: Observe that Control sheet writes actual section value for first entry, None for subsequent entries on unfixed code, then write test to verify this continues after fix
2. **Cell Style Preservation**: Observe that cell styles (font, fill, border, alignment) are cloned correctly on unfixed code, then write test to verify this continues after fix
3. **Other Sheets Preservation**: Observe that non-affected sheets (Cover, Layout, etc.) work correctly on unfixed code, then write test to verify this continues after fix

### Unit Tests

- Test that horizontal merges are cloned from template row to data rows for each affected sheet
- Test that section deduplication logic writes actual value for first entry, None for subsequent entries
- Test that cell styles are cloned correctly (font, fill, border, alignment, number_format)
- Test edge cases: 1 entry (no overflow), 3 entries (exact SEED_ROWS), 10 entries (overflow)

### Property-Based Tests

- Generate random number of entries (1-100) and verify horizontal merges are cloned to all data rows
- Generate random section values and verify deduplication logic works correctly (first entry has value, subsequent have None)
- Generate random cell style configurations and verify styles are preserved after fix

### Integration Tests

- Test full CLI pipeline with sample MD files for each affected sheet
- Test that output XLSX files have correct horizontal merges in all data rows
- Test that section deduplication works correctly in Control sheet without vertical merge
- Test that visual appearance matches expected output (compare with sample file)
