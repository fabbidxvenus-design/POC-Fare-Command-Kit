# Bugfix Requirements Document

## Introduction

This document specifies the requirements for fixing the annotation field matching issue in the MD-to-XLSX screen capture system. Currently, annotations (circle numbers ①, ②, ③, etc.) may be assigned to the WRONG DOM elements/fields despite the POC web application being AUTO-GENERATED from the design-specs (MD files).

**Critical Context**: The POC is auto-generated from design-specs and is NOT manually modified. This means DOM input labels SHOULD MATCH field names in design-specs exactly (or very closely). Only 1-2 items might be missing due to incomplete POC generator implementation.

**Root Cause**: The matching logic is FAILING to match labels that SHOULD be matching. Since POC is generated from MD files, we should expect HIGH match rates (90%+), not the current low rates. The bug is NOT that labels are inherently different - the bug is that the matching algorithm fails to recognize labels that are identical or nearly identical.

**Possible Failure Reasons**:
- Whitespace/formatting differences (e.g., "担当者名01" vs "担当者名 01")
- Unicode normalization issues (different Unicode representations of same characters)
- Case sensitivity issues
- Selector issues (matching logic looking at wrong DOM elements)
- Timing issues (DOM elements not fully loaded when matching occurs)
- Hidden/duplicate elements (matching logic finds wrong instance of same label)

The MD files are the source of truth and immutable. The annotation system must fix the matching logic to correctly identify DOM elements that correspond to MD field specifications.

This bugfix focuses on Search and Edit Form sections where field matching is critical.

## Bug Analysis

### Current Behavior (Defect)

1.1 WHEN the system matches MD field names to DOM elements that should be identical or nearly identical (since POC is auto-generated from MD) THEN the matching logic fails to recognize the match due to whitespace differences, Unicode normalization issues, or selector problems, resulting in low match rates (e.g., 12/13 or 13/29 instead of expected 90%+)

1.2 WHEN DOM elements have minor formatting differences from MD field names (e.g., "担当者名01" in MD vs "担当者名 01" in DOM with extra space) THEN the fuzzy matching algorithm fails to recognize these as the same field, causing annotations to be skipped or assigned to wrong elements

1.3 WHEN the system queries DOM elements using CSS selectors THEN it may be looking at the wrong elements (e.g., hidden duplicates, wrong label associations, or elements not yet loaded), causing matching to fail even when correct labels exist in the DOM

1.4 WHEN positional fallback is used as a last resort THEN it may assign annotations to wrong fields because the matching logic has already failed to find the correct elements, not because labels are inherently different

1.5 WHEN a user compares the annotated screenshot to the MD specification table THEN many fields are missing annotations or have annotations on wrong fields, despite the POC being generated from the same MD specification

### Expected Behavior (Correct)

2.1 WHEN the system matches MD field names to DOM elements that are auto-generated from the same MD specification THEN the matching logic SHALL achieve HIGH match rates (90%+ expected) by correctly handling whitespace variations, Unicode normalization, and minor formatting differences

2.2 WHEN DOM elements have minor formatting differences from MD field names (e.g., extra spaces, different Unicode representations) THEN the matching algorithm SHALL normalize and compare strings in a way that recognizes them as the same field (e.g., "担当者名01" matches "担当者名 01")

2.3 WHEN the system queries DOM elements using CSS selectors THEN it SHALL target the correct visible input elements and their associated labels, avoiding hidden duplicates, wrong label associations, or timing issues that cause matching failures

2.4 WHEN the matching logic processes a form section THEN it SHALL correctly identify and match at least 90% of fields (since POC is auto-generated), with failures only occurring for the 1-2 items that may be missing due to incomplete POC generator implementation

2.5 WHEN a user compares the annotated screenshot to the MD specification table THEN each circle number SHALL appear on the correct field as specified in the corresponding MD table row, with high coverage (90%+) of all specified fields

### Unchanged Behavior (Regression Prevention)

3.1 WHEN annotations are assigned `item_number` values THEN the system SHALL CONTINUE TO use the MD file's item order (1-indexed position in the items list) as the source of truth for numbering

3.2 WHEN DataGrid sections are processed THEN the system SHALL CONTINUE TO handle them according to existing logic (DataGrid column matching is separate from form field matching)

3.3 WHEN exact match succeeds (after normalization) THEN the system SHALL CONTINUE TO use the existing matching logic without modification (only improve handling of near-matches and failed matches)

3.4 WHEN annotations are drawn for successfully matched fields THEN the system SHALL CONTINUE TO skip fields that were not matched in the DOM (no misleading annotations)

3.5 WHEN the `FieldBBox` data structure is used THEN the system SHALL CONTINUE TO preserve all existing fields (`field_name`, `item_number`, `x`, `y`, `width`, `height`) without breaking changes

3.6 WHEN fields are located in hidden tabs or panels not visible during capture THEN the system SHALL CONTINUE TO skip those fields (cannot annotate invisible elements)

3.7 WHEN the 1-2 items that may be missing from POC (due to incomplete generator implementation) are encountered THEN the system SHALL CONTINUE TO skip those fields gracefully without errors
