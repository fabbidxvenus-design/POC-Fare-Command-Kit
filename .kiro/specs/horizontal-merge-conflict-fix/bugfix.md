# Bugfix Requirements Document

## Introduction

Trong quá trình xuất file XLSX cho 4 sheets (項目制御仕様, 項目移送一覧, イベント一覧, バリデーション仕様), các horizontal cell merges (như E:G, H:R, S:V, v.v.) không được clone sang các data rows. Chỉ có template row có merges, các rows tiếp theo không có merges nào cả.

Root cause: Vertical merge cho cột 区分 (A:D) xung đột với horizontal merges. Excel/openpyxl tự động unmerge các ranges chồng lấn nhau.

User đã chọn Option A: Giữ horizontal merges, loại bỏ vertical merge cho cột 区分.

## Bug Analysis

### Current Behavior (Defect)

1.1 WHEN writing data to Control sheet (項目制御仕様) with multiple entries THEN the system applies vertical merge A:D for section column which automatically unmerges all horizontal merges in affected rows

1.2 WHEN writing data to Transfer sheet (項目移送一覧) with multiple entries THEN the system does not clone horizontal merges from template row 9 to subsequent data rows

1.3 WHEN writing data to Events sheet (イベント一覧) with multiple entries THEN the system does not clone horizontal merges from template row 8 to subsequent data rows

1.4 WHEN writing data to Validation sheet (バリデーション仕様) with multiple entries THEN the system does not clone horizontal merges from template row 10 to subsequent data rows

1.5 WHEN vertical merge is applied to section column (A:D) in Control sheet THEN openpyxl automatically unmerges overlapping horizontal merges in the same row range

### Expected Behavior (Correct)

2.1 WHEN writing data to Control sheet with multiple entries THEN the system SHALL clone horizontal merges (E:G, H:R, S:V, etc.) from template row 10 to all data rows AND SHALL NOT apply vertical merge to section column (A:D)

2.2 WHEN writing data to Transfer sheet with multiple entries THEN the system SHALL clone horizontal merges from template row 9 to all data rows (row 9, 10, 11, ...)

2.3 WHEN writing data to Events sheet with multiple entries THEN the system SHALL clone horizontal merges from template row 8 to all data rows (row 8, 9, 10, ...)

2.4 WHEN writing data to Validation sheet with multiple entries THEN the system SHALL clone horizontal merges from template row 10 to all data rows (row 10, 11, 12, ...)

2.5 WHEN section field has duplicate values in Control sheet THEN the system SHALL write the section value to the first entry of each section AND write None to subsequent entries in the same section (deduplication without vertical merge)

### Unchanged Behavior (Regression Prevention)

3.1 WHEN writing data to any sheet THEN the system SHALL CONTINUE TO clone cell styles (font, fill, border, alignment, number_format) from template row to data rows

3.2 WHEN writing data to sheets without section deduplication (Transfer, Events, Validation) THEN the system SHALL CONTINUE TO write all field values normally without any deduplication logic

3.3 WHEN inserting rows for overflow entries THEN the system SHALL CONTINUE TO use insert_rows_safe to preserve existing merges in template rows

3.4 WHEN clearing placeholder rows THEN the system SHALL CONTINUE TO overwrite placeholder cells with None to prevent phase-07 leak errors

3.5 WHEN writing to Control sheet THEN the system SHALL CONTINUE TO deduplicate section field values (write actual value for first entry, None for subsequent entries in same section)
