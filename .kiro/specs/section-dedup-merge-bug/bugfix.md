# Bugfix Requirements Document

## Introduction

This document specifies the fix for inconsistent cell merging behavior in table sections when the number of entries exceeds SEED_ROWS (3). The bug affects multiple sheets (項目制御仕様/control, 項目移送一覧/transfer, イベント一覧/events, バリデーション仕様/validation) where section columns fail to merge properly for rows beyond the first 3 entries.

The root cause is in `_table_section_helper.py` where the deduplication logic assumes the first entry can write `None` to the section field because the template has a pre-filled value. This assumption breaks when more than SEED_ROWS entries are inserted, as the newly inserted rows don't inherit the template's pre-merged section values.

## Bug Analysis

### Current Behavior (Defect)

1.1 WHEN a section has more than 3 entries (> SEED_ROWS) THEN the system writes `None` to the section field for the first entry of that section

1.2 WHEN new rows are inserted beyond SEED_ROWS via `insert_rows_safe` THEN the system does not copy the template's pre-merged section cell values to the inserted rows

1.3 WHEN the first entry of a section writes `None` to an inserted row's section field THEN the system leaves that cell blank with no value to merge

1.4 WHEN rows 1-3 are within SEED_ROWS THEN the system appears to have proper merging because the template's pre-filled section values are preserved

1.5 WHEN rows 4+ are beyond SEED_ROWS THEN the system shows empty section cells with no merging because `None` was written to blank cells

### Expected Behavior (Correct)

2.1 WHEN a section has more than 3 entries (> SEED_ROWS) THEN the system SHALL write the actual section value (not `None`) to the first entry's section field

2.2 WHEN the first entry of a section is written THEN the system SHALL ensure the section field contains the actual section value regardless of whether the row is within or beyond SEED_ROWS

2.3 WHEN multiple entries belong to the same section THEN the system SHALL write the section value to the first entry and `None` to subsequent entries for proper deduplication

2.4 WHEN rows are inserted beyond SEED_ROWS THEN the system SHALL produce the same merging behavior as rows within SEED_ROWS

2.5 WHEN a section spans rows both within and beyond SEED_ROWS THEN the system SHALL maintain consistent merging across all rows in that section

### Unchanged Behavior (Regression Prevention)

3.1 WHEN a section has 3 or fewer entries (≤ SEED_ROWS) THEN the system SHALL CONTINUE TO produce correct cell merging as it currently does

3.2 WHEN entries have no dedup_section_field specified THEN the system SHALL CONTINUE TO write all values without deduplication logic

3.3 WHEN a section changes (new section value) THEN the system SHALL CONTINUE TO write the new section value to mark the section boundary

3.4 WHEN subsequent entries in the same section are written THEN the system SHALL CONTINUE TO write `None` for deduplication

3.5 WHEN placeholder rows need clearing THEN the system SHALL CONTINUE TO clear them correctly to prevent placeholder leaks

3.6 WHEN row styles need cloning from template THEN the system SHALL CONTINUE TO use the template_row parameter correctly
