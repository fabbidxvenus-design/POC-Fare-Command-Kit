# Bugfix Requirements Document

## Introduction

The annotation system fails to correctly match field names from MD specification files to their corresponding DOM elements during XLSX screenshot annotation. This causes numbered annotation circles to be placed at incorrect positions using a hardcoded even-distribution formula instead of actual DOM coordinates, resulting in misalignment of 94-404px from the actual field positions.

The root cause is that MD field names (項目名) don't match DOM labels exactly (e.g., MD has "得意先名" but DOM has "業者名"), and different screen types have different DOM structures (forms with labels, forms with only placeholders, datagrids with column headers). The current fuzzy matching with threshold 0.4 is insufficient to handle these variations.

## Bug Analysis

### Current Behavior (Defect)

1.1 WHEN MD field name differs from DOM label text (e.g., "得意先名" vs "業者名") THEN the system fails to match the field and falls back to hardcoded even-distribution formula

1.2 WHEN a screen uses placeholders instead of form-item labels (e.g., DriverMaster edit form) THEN the system fails to match fields because it only queries form-item labels

1.3 WHEN a screen uses datagrid column headers with aria-labels (e.g., DriverMaster data grid) THEN the system fails to match fields because fuzzy matching score is below threshold 0.4

1.4 WHEN field matching fails for any reason THEN annotations are placed 94-404px off from actual field positions using hardcoded formula

### Expected Behavior (Correct)

2.1 WHEN MD field name differs from DOM label text THEN the system SHALL successfully match fields using multiple matching strategies (exact match, fuzzy match, field order fallback)

2.2 WHEN a screen uses placeholders instead of form-item labels THEN the system SHALL match fields by querying placeholder text as an alternative strategy

2.3 WHEN a screen uses datagrid column headers with aria-labels THEN the system SHALL match fields by querying aria-label text with appropriate cleaning and threshold adjustment

2.4 WHEN field matching succeeds using any strategy THEN annotations SHALL be placed at correct DOM coordinates (within ±10px tolerance)

### Unchanged Behavior (Regression Prevention)

3.1 WHEN field matching succeeds with current implementation (exact or high-confidence fuzzy match) THEN the system SHALL CONTINUE TO place annotations at correct DOM coordinates

3.2 WHEN capturing screenshots without annotation (annotate=False) THEN the system SHALL CONTINUE TO capture screenshots without attempting field matching

3.3 WHEN capturing overview screenshots (S0) THEN the system SHALL CONTINUE TO annotate section bounding boxes without field-level matching

3.4 WHEN field_bboxes list is empty or None THEN the system SHALL CONTINUE TO fall back to hardcoded even-distribution formula as last resort
