# Task 3.1: Comprehensive Diagnostic Logging - Summary

## Overview

Task 3.1 adds comprehensive diagnostic logging to the `find_field_bboxes` function in `capturer/browser_driver.py` to help understand WHY field matching is failing.

## Diagnostic Information Added

### 1. Timing Information
- **When**: At the start of `find_field_bboxes`
- **What**: Timestamp, section selector, number of fields, confidence threshold
- **Purpose**: Track when query occurs relative to setup flow

Example output:
```
================================================================================
DIAGNOSTIC: find_field_bboxes called
================================================================================
Timestamp: 2026-04-28 16:51:21
Section selector: None
Number of fields to match: 4
Confidence threshold: 0.4
================================================================================
```

### 2. All DOM Elements Found
- **When**: After DOM query completes
- **What**: All elements with their text sources (before filtering)
- **Purpose**: See what elements are available for matching

Example output:
```
================================================================================
DIAGNOSTIC: All DOM elements found (before filtering)
================================================================================
  Element #0: texts=['運送会社コード', '運送会社コード'], bbox={'x': 100, 'y': 50, 'width': 200, 'height': 32}
  Element #1: texts=['業者名'], bbox={'x': 100, 'y': 100, 'width': 200, 'height': 32}
  Element #2: texts=['例: 2024-01-01'], bbox={'x': 100, 'y': 150, 'width': 200, 'height': 32}
  Element #3: texts=['標準出社時間'], bbox={'x': 100, 'y': 200, 'width': 200, 'height': 32}
================================================================================
```

### 3. Normalized MD Fields vs DOM Labels Side-by-Side
- **When**: After normalization
- **What**: Original and normalized versions of both MD fields and DOM labels
- **Purpose**: Identify whitespace, Unicode, or case differences

Example output:
```
================================================================================
DIAGNOSTIC: Normalized MD fields vs DOM labels
================================================================================
MD Fields (normalized):
  #1: '運送会社コード' → '運送会社コード'
  #2: '得意先名' → '得意先名'
  #3: '日付' → '日付'
  #4: '出社時間' → '出社時間'
--------------------------------------------------------------------------------
DOM Elements (normalized):
  Element #0: ['運送会社コード', '運送会社コード'] → ['運送会社コード', '運送会社コード']
  Element #1: ['業者名'] → ['業者名']
  Element #2: ['例: 2024-01-01'] → ['例: 2024-01-01']
  Element #3: ['標準出社時間'] → ['標準出社時間']
================================================================================
```

### 4. Fuzzy Match Scores for ALL Candidates
- **When**: During fuzzy matching phase
- **What**: Top 5 candidates for each field with detailed scores (partial, token_sort, token_set, cleaned)
- **Purpose**: Understand why certain matches succeed or fail

Example output:
```
================================================================================
DIAGNOSTIC: Fuzzy matching scores for all candidates
================================================================================
Field #1 '運送会社コード': EXACT MATCH (skipping fuzzy)
Field #2 '得意先名':
  Element #1 '業者名': score=0.50 (partial=0.50, token_sort=0.29, token_set=0.29, cleaned=0.50)
  Element #0 '運送会社コード': score=0.00 (partial=0.00, token_sort=0.00, token_set=0.00, cleaned=0.00)
  Element #2 '例: 2024-01-01': score=0.00 (partial=0.00, token_sort=0.00, token_set=0.00, cleaned=0.00)
  Element #3 '標準出社時間': score=0.00 (partial=0.00, token_sort=0.00, token_set=0.00, cleaned=0.00)
  ✓ FUZZY MATCH: score=0.50 >= threshold=0.40
Field #3 '日付':
  Element #0 '運送会社コード': score=0.00 (partial=0.00, token_sort=0.00, token_set=0.00, cleaned=0.00)
  Element #1 '業者名': score=0.00 (partial=0.00, token_sort=0.00, token_set=0.00, cleaned=0.00)
  Element #2 '例: 2024-01-01': score=0.00 (partial=0.00, token_sort=0.00, token_set=0.00, cleaned=0.00)
  Element #3 '標準出社時間': score=0.00 (partial=0.00, token_sort=0.00, token_set=0.00, cleaned=0.00)
  ✗ NO MATCH: best_score=0.00 < threshold=0.40
Field #4 '出社時間':
  Element #3 '標準出社時間': score=1.00 (partial=1.00, token_sort=0.80, token_set=0.80, cleaned=1.00)
  Element #0 '運送会社コード': score=0.25 (partial=0.25, token_sort=0.18, token_set=0.18, cleaned=0.25)
  Element #1 '業者名': score=0.00 (partial=0.00, token_sort=0.00, token_set=0.00, cleaned=0.00)
  Element #2 '例: 2024-01-01': score=0.00 (partial=0.00, token_sort=0.00, token_set=0.00, cleaned=0.00)
  ✓ FUZZY MATCH: score=1.00 >= threshold=0.40
================================================================================
```

### 5. Positional Fallback Matching
- **When**: When positional fallback is used
- **What**: Which fields are matched to which elements by position
- **Purpose**: Track when fallback strategy is used

Example output:
```
================================================================================
DIAGNOSTIC: Positional fallback matching
================================================================================
  Field #3 '日付' → Element #2 (positional)
================================================================================
```

### 6. Matching Summary
- **When**: At the end of `find_field_bboxes`
- **What**: Total fields, total elements, match rate, breakdown by strategy, unmatched fields, elapsed time
- **Purpose**: High-level overview of matching results

Example output:
```
================================================================================
DIAGNOSTIC: Matching Summary
================================================================================
Total fields to match: 4
Total DOM elements found: 4
Successfully matched: 4/4 (100.0%)
  - Exact matches: 1
  - Fuzzy matches: 2
  - Positional matches: 1
Unmatched fields: 0
Elapsed time: 0.009 seconds
================================================================================
```

## How to View Diagnostic Logs

### Option 1: Run Tests with Log Output
```bash
python -m pytest v8_md_to_xlsx/tests/test_diagnostic_logging.py -v -s --log-cli-level=INFO
```

### Option 2: Run Capture Pipeline
```bash
python -m capturer design-specs/DriverMaster-基本設計_v2.md --app-dir <path> --out-dir <path>
```

The logs will be written to the console at INFO level.

## Benefits

1. **Identify Whitespace Issues**: See normalized strings side-by-side to spot extra spaces
2. **Identify Unicode Issues**: See if Unicode normalization is working correctly
3. **Identify Fuzzy Match Failures**: See exact scores for all candidates to understand why matches fail
4. **Identify Timing Issues**: See when query occurs and how many elements are found
5. **Identify Selector Issues**: See which elements are found by the CSS selector
6. **Track Match Strategies**: See which strategy (exact, fuzzy, positional) is used for each field

## Next Steps

After collecting diagnostic data from real screens:
- Phase 2: Implement enhanced string normalization based on findings
- Phase 3: Improve CSS selectors and visibility checks based on findings
- Phase 4: Add additional fuzzy matching strategies based on findings
