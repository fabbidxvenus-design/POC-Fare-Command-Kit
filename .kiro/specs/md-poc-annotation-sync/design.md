# MD-POC Annotation Sync Bugfix Design

## Overview

This bugfix addresses annotation position mismatches between MD design specification files and POC screenshots. POC screenshots serve as the authoritative source of truth for UI annotations. The bug manifests when annotation numbering and positions in MD files do not match the corresponding POC screenshot annotations, causing confusion for developers and testers.

The fix strategy involves:
1. Extracting annotation metadata from POC screenshots (using image analysis or filename patterns)
2. Parsing MD files to locate annotation references
3. Synchronizing MD annotation positions/numbering to match POC ground truth
4. Preserving all non-annotation content in MD files

## Glossary

- **Bug_Condition (C)**: The condition that triggers the bug - when MD design spec annotations do not match POC screenshot annotations
- **Property (P)**: The desired behavior - MD annotations should exactly match POC screenshot annotations in numbering and position
- **Preservation**: All non-annotation content in MD files (text descriptions, tables, specifications) must remain unchanged
- **POC Screenshot**: PNG image files in `v8_md_to_xlsx/screens-v8/POC/*/` directories that serve as ground truth for UI annotations
- **MD Design Spec**: Markdown files in `v8_md_to_xlsx/design-specs/` that document screen specifications
- **Annotation**: Numbered markers (e.g., "1", "2", "3") that appear in both POC screenshots and MD files to identify UI elements
- **Annotation Position**: The location and numbering of an annotation marker in relation to UI elements
- **Ground Truth**: The authoritative, correct source of information (POC screenshots in this case)

## Bug Details

### Bug Condition

The bug manifests when a developer or tester compares MD design specification files with POC screenshots and discovers that annotation numbering or positions do not match. The MD file may reference annotation "1" for a field that is labeled "3" in the POC screenshot, or annotations may be missing entirely.

**Formal Specification:**
```
FUNCTION isBugCondition(input)
  INPUT: input of type { mdFilePath: string, pocScreenshotPath: string }
  OUTPUT: boolean
  
  mdAnnotations := extractAnnotationsFromMD(input.mdFilePath)
  pocAnnotations := extractAnnotationsFromPOC(input.pocScreenshotPath)
  
  RETURN NOT annotationsMatch(mdAnnotations, pocAnnotations)
         AND pocAnnotations.length > 0
         AND mdAnnotations.length > 0
END FUNCTION

FUNCTION annotationsMatch(mdAnnotations, pocAnnotations)
  IF mdAnnotations.length != pocAnnotations.length THEN
    RETURN false
  END IF
  
  FOR EACH annotation IN mdAnnotations DO
    correspondingPOC := findByElementId(pocAnnotations, annotation.elementId)
    IF correspondingPOC IS NULL THEN
      RETURN false
    END IF
    IF annotation.number != correspondingPOC.number THEN
      RETURN false
    END IF
  END FOR
  
  RETURN true
END FUNCTION
```

### Examples

- **DriverMaster-基本設計_v2.md**: MD file references annotation "1" for "業者" field, but POC screenshot shows this field with annotation "2"
- **TokuisakiMaster-基本設計_v2.md**: MD file has 15 annotations in search area, but POC screenshot shows 12 annotations with different numbering
- **InvoiceRegistration-基本設計_v2.md**: MD file annotation "5" points to "配送日" field, but POC screenshot shows "配送日" with annotation "7"
- **Edge case**: MD file has no annotations for a section that POC screenshot clearly shows with 5 numbered annotations - expected behavior is to add all 5 annotations to MD

## Expected Behavior

### Preservation Requirements

**Unchanged Behaviors:**
- All non-annotation content in MD files must remain exactly as-is (section headers, descriptions, tables, specifications, mermaid diagrams)
- MD file structure and formatting must be preserved (markdown syntax, indentation, line breaks)
- MD files for screens not in the affected list must remain completely untouched
- POC screenshot files must never be modified (read-only access)

**Scope:**
All MD file content that does NOT involve annotation numbering or annotation position references should be completely unaffected by this fix. This includes:
- Section text and descriptions
- Table content (except annotation number columns)
- Code blocks and examples
- Mermaid diagrams
- Metadata and headers

## Hypothesized Root Cause

Based on the bug description, the most likely issues are:

1. **Manual Annotation Mismatch**: MD files were created or updated manually without referencing the latest POC screenshots, leading to annotation drift over time

2. **Screenshot Update Without MD Sync**: POC screenshots were regenerated or updated with new annotation positions, but corresponding MD files were not updated to reflect the changes

3. **Copy-Paste Errors**: Annotations were copied from one MD file to another without adjusting numbering to match the specific POC screenshot

4. **Missing Annotation Extraction Process**: There is no automated process to extract annotations from POC screenshots and validate/sync them with MD files

## Correctness Properties

Property 1: Bug Condition - MD Annotations Match POC Annotations

_For any_ MD design spec file and its corresponding POC screenshot where annotations exist in both sources, the fixed synchronization process SHALL ensure that every annotation number and position in the MD file exactly matches the annotation number and position in the POC screenshot, with POC serving as the authoritative source.

**Validates: Requirements 2.1, 2.2, 2.3**

Property 2: Preservation - Non-Annotation Content Unchanged

_For any_ MD file content that is NOT an annotation reference (section text, tables, descriptions, diagrams), the fixed synchronization process SHALL produce exactly the same content as the original MD file, preserving all non-annotation information without modification.

**Validates: Requirements 3.1, 3.2, 3.3**

## Fix Implementation

### Changes Required

Assuming our root cause analysis is correct:

**Approach**: Create a synchronization tool that extracts annotation metadata from POC screenshots and updates MD files to match.

**File**: New script `sync_md_poc_annotations.py` (or similar)

**Specific Changes**:

1. **POC Annotation Extraction**: 
   - Parse POC screenshot filenames to identify screen sections (e.g., `s1-141-search-area.png` → section 1.4.1 search area)
   - Use OCR or image analysis to detect numbered annotation markers in POC screenshots
   - Extract annotation positions (x, y coordinates) and numbers from screenshots
   - Build annotation metadata: `{ sectionId: "1.4.1", annotations: [{ number: 1, elementName: "業者", x: 100, y: 50 }, ...] }`

2. **MD File Parsing**:
   - Read MD design spec files and identify annotation reference patterns
   - Common patterns: table rows with "No." column, inline references like "項目1", numbered lists
   - Extract current annotation numbers and associated element names
   - Build MD annotation metadata: `{ sectionId: "1.4.1", annotations: [{ number: 1, elementName: "業者" }, ...] }`

3. **Annotation Matching**:
   - Match POC annotations to MD annotations by element name (fuzzy matching for Japanese text)
   - Identify mismatches: POC annotation number ≠ MD annotation number for same element
   - Identify missing annotations: POC has annotation but MD does not
   - Identify extra annotations: MD has annotation but POC does not (should be removed)

4. **MD File Update**:
   - For each mismatch, update MD annotation number to match POC
   - For missing annotations, add new rows/entries to MD tables
   - For extra annotations, remove from MD (or flag for manual review)
   - Preserve all non-annotation content (text, formatting, structure)
   - Write updated MD file back to disk

5. **Validation**:
   - Re-parse updated MD file and verify annotations now match POC
   - Generate diff report showing changes made
   - Flag any unresolved mismatches for manual review

### Implementation Considerations

- **OCR Accuracy**: If using OCR to extract annotations from screenshots, accuracy may vary. Consider using filename patterns or manual annotation metadata files as fallback
- **Element Name Matching**: Japanese text matching may require fuzzy matching or normalization (e.g., full-width vs half-width characters)
- **Table Structure Preservation**: MD tables have specific formatting; updates must preserve column alignment and markdown syntax
- **Backup**: Create backup of original MD files before modification

## Testing Strategy

### Validation Approach

The testing strategy follows a two-phase approach: first, surface counterexamples that demonstrate the bug on unfixed MD files, then verify the fix works correctly and preserves existing behavior.

### Exploratory Bug Condition Checking

**Goal**: Surface counterexamples that demonstrate the bug BEFORE implementing the fix. Confirm or refute the root cause analysis. If we refute, we will need to re-hypothesize.

**Test Plan**: Write tests that compare POC screenshot annotations with MD file annotations for each affected file. Run these tests on the UNFIXED MD files to observe failures and understand the root cause.

**Test Cases**:
1. **DriverMaster Annotation Mismatch**: Compare `DriverMaster-基本設計_v2.md` section 1.4.1 with `POC/DriverMaster/s1-141-search-area.png` (will fail on unfixed MD)
2. **TokuisakiMaster Annotation Count**: Compare annotation count in `TokuisakiMaster-基本設計_v2.md` section 1.4.1 with `POC/TokuisakiMaster/s1-141-search-area.png` (will fail on unfixed MD)
3. **InvoiceRegistration Position Mismatch**: Compare annotation positions in `InvoiceRegistration-基本設計_v2.md` with POC screenshots (will fail on unfixed MD)
4. **Missing Annotations**: Identify sections in MD files that have no annotations but POC screenshots show numbered markers (will fail on unfixed MD)

**Expected Counterexamples**:
- MD annotation numbers do not match POC annotation numbers for the same UI element
- Possible causes: manual editing without POC reference, POC screenshot updates without MD sync, copy-paste errors

### Fix Checking

**Goal**: Verify that for all inputs where the bug condition holds, the fixed synchronization process produces the expected behavior.

**Pseudocode:**
```
FOR ALL (mdFile, pocScreenshot) WHERE isBugCondition({mdFile, pocScreenshot}) DO
  result := syncAnnotations(mdFile, pocScreenshot)
  ASSERT annotationsMatch(result.mdAnnotations, pocScreenshot.annotations)
END FOR
```

**Test Cases**:
1. **Sync DriverMaster**: Run sync tool on DriverMaster files, verify MD annotations now match POC
2. **Sync TokuisakiMaster**: Run sync tool on TokuisakiMaster files, verify MD annotations now match POC
3. **Sync All Affected Files**: Run sync tool on all 6 affected files, verify all annotations match POC
4. **Verify Annotation Numbers**: For each synced file, assert that annotation numbers in MD exactly match POC screenshot numbers

### Preservation Checking

**Goal**: Verify that for all inputs where the bug condition does NOT hold, the fixed synchronization process produces the same result as the original MD file.

**Pseudocode:**
```
FOR ALL mdContent WHERE NOT isAnnotationContent(mdContent) DO
  ASSERT originalMD(mdContent) = syncedMD(mdContent)
END FOR
```

**Testing Approach**: Property-based testing is recommended for preservation checking because:
- It generates many test cases automatically across the input domain
- It catches edge cases that manual unit tests might miss
- It provides strong guarantees that behavior is unchanged for all non-annotation content

**Test Plan**: Observe behavior on UNFIXED MD files first for non-annotation content, then write property-based tests capturing that behavior.

**Test Cases**:
1. **Section Text Preservation**: Verify that section headers, descriptions, and explanatory text remain unchanged after sync
2. **Table Structure Preservation**: Verify that table formatting, column headers, and non-annotation columns remain unchanged
3. **Mermaid Diagram Preservation**: Verify that mermaid flowcharts and diagrams remain unchanged
4. **Unaffected File Preservation**: Verify that MD files not in the affected list remain completely unchanged

### Unit Tests

- Test POC annotation extraction for each screenshot type (search area, data grid, edit form)
- Test MD annotation parsing for different table formats and annotation patterns
- Test annotation matching algorithm with various element name variations
- Test MD file update logic preserves markdown formatting

### Property-Based Tests

- Generate random MD file structures and verify sync tool preserves non-annotation content
- Generate random annotation mismatches and verify sync tool corrects them to match POC
- Test that sync tool is idempotent (running twice produces same result as running once)

### Integration Tests

- Test full sync workflow: extract POC annotations → parse MD → match → update MD → validate
- Test sync tool on all 6 affected files and verify results
- Test that synced MD files can be successfully parsed by downstream tools (e.g., MD to XLSX converter)
