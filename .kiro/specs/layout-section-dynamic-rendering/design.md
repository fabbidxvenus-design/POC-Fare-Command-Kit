# Design Document: Layout Section Dynamic Rendering

## Overview

Fix two bugs in `layout_writer.py` related to S1/S2/S3 section rendering in the 画面レイアウト sheet:

1. **Bug 1**: Empty sections rendered when screen has fewer than 3 subsections in MD 1.4
2. **Bug 2**: Section header missing area type label (e.g., "■ 検索条件エリア") below the section title

The fix uses a **dynamic section rendering** approach: instead of iterating hardcoded S1/S2/S3 keys, only render sections that have actual data, and delete unused template rows.

---

## Root Cause Analysis

### Bug 1 — Empty sections

In `write_layout()`, the loop iterates all 3 keys in `_SECTION_DEFS` regardless of how many groups exist:

```python
for idx, key in enumerate(section_keys, start=1):  # always S1, S2, S3
    defn = _SECTION_DEFS[key]
    if idx - 1 < len(groups):
        ...  # write section
    else:
        # No data — but still leaves title row and item rows in template!
        actual_item_start = defn["item_start"] + row_offset
        for i in range(defn["slots"]):
            _set_cell(ws, actual_item_start + i, AF, None)
            _set_cell(ws, actual_item_start + i, AP, None)
```

The `else` branch clears item cells but does NOT clear the section title row (column A) nor the area type row. The template still has "■ S3: 編集フォーム" and "■ 編集フォーム" text in those rows.

### Bug 2 — Missing area type

`_write_section_items()` only writes the section title:
```python
_set_cell(ws, actual_title, _COL("A"), f"■ S{section_idx}: {section_name}（{n}項目）")
```

But the template has a second row below the title for the area type label (e.g., "■ 検索条件エリア"). This row is never written — it retains the old placeholder text from the template.

The `section_name` in `_group_items_from_item_list()` comes from `entry.section`, which is the **area type** (e.g., "車両勢力情報入力エリア"). The **section title** (subsection heading from MD) is not currently stored separately.

---

## Data Flow Analysis

### Current data flow for section names

```
MD: #### 1.4.1 車両勢力情報入力エリア (Vehicle Power Section)
         ↓ parse_item_list_tables()
section = re.sub(r"^\d+(\.\d+)*\s*", "", title)   # strip "1.4.1 "
section = re.sub(r"\s*\(.*\)", "", section).strip() # strip "(Vehicle Power Section)"
         ↓
ItemEntry.section = "車両勢力情報入力エリア"
         ↓ _group_items_from_item_list()
groups = {"車両勢力情報入力エリア": [(item_name, type), ...]}
         ↓ _write_section_items()
title cell = "■ S1: 車両勢力情報入力エリア（9項目）"
area type cell = ??? (not written)
```

### Template row structure for each section (S1 example)

```
Row 28: [A] "■ S1: 車両勢力情報入力エリア（9項目）"   ← section title (col A)
Row 29: [AF] "■ 検索条件エリア"                        ← area type (col AF)  ← BUG: not written
Row 30: [AF] "項目名"  [AP] "種別"                     ← table header
Row 31: [AF] "1. 配車情報チェック"  [AP] "CCheckBox"   ← item 1
Row 32: [AF] "2. 配車日"           [AP] "TextInput"    ← item 2
...
Row 35: [AF] "5. ..."              [AP] "..."           ← item 5 (last slot)
```

The area type row (row 29 for S1) is a separate row between the section title and the table header.

---

## Fix Design

### Approach: Clear unused sections by deleting rows

Instead of leaving empty section rows in the sheet, delete the rows for unused sections. This is cleaner than trying to clear individual cells.

**Key insight**: The template has S1/S2/S3 at fixed rows. When a screen has only N < 3 sections, we:
1. Write sections 1..N normally (with area type)
2. Delete the rows for sections N+1..3 from bottom to top (to avoid row shift issues)

### Changes to `layout_writer.py`

#### 1. Add area type row offset constant

The template has a fixed structure per section:
- `title_row + 0`: section title (col A)
- `title_row + 1`: area type label (col AF) ← new: write `■ {area_type}`
- `title_row + 2`: table header row
- `title_row + 3` .. `title_row + 2 + slots`: item rows

Update `_SECTION_DEFS` to include `area_type_row` offset:

```python
_SECTION_DEFS = {
    "S1": {"title": 28, "area_type": 29, "item_start": 31, "slots": 5, "block_end": 36},
    "S2": {"title": 38, "area_type": 39, "item_start": 41, "slots": 5, "block_end": 46},
    "S3": {"title": 47, "area_type": 48, "item_start": 50, "slots": 5, "block_end": 55},
}
```

`block_end` = last row of the section block (used for row deletion).

#### 2. Update `_write_section_items()` to write area type

Add `area_type` parameter and write it to `title_row + 1`:

```python
def _write_section_items(
    ws, title_row, area_type_row, item_start_row, slots,
    section_idx, section_title, area_type, items, row_offset
) -> int:
    actual_title = title_row + row_offset
    actual_area_type = area_type_row + row_offset
    actual_item_start = item_start_row + row_offset

    _set_cell(ws, actual_title, _COL("A"),
              f"■ S{section_idx}: {section_title}（{len(items)}項目）")
    _set_cell(ws, actual_area_type, AF,
              f"■ {area_type}" if area_type else None)
    ...
```

#### 3. Update `_group_items_from_item_list()` to return section title

Currently `entry.section` = area type (e.g., "車両勢力情報入力エリア"). The section title from the MD heading (e.g., "車両勢力情報入力エリア") is the same string in this case — the area type IS the section title for these screens.

However, to properly support the format `■ S1: {heading_title}（N項目）` vs `■ {area_type}`, we need to understand what each should contain:

- **Section title** (row 28, col A): Full subsection heading from MD, e.g., "車両勢力情報入力エリア"  
- **Area type** (row 29, col AF): Same value — the area type label, e.g., "検索条件エリア" or "一覧グリッド" or "編集フォーム"

Looking at the current output vs expected:
```
Current:  ■ S1: 車両勢力情報入力エリア（9項目）
          ■ 検索条件エリア                        ← this is the area_type from template
```

The `entry.section` = "車両勢力情報入力エリア" is used as section title. The area type "検索条件エリア" comes from the **template placeholder** that was never overwritten.

**Conclusion**: The area type label in the template (検索条件エリア, 一覧グリッド, 編集フォーム) is a **fixed label per section position** in the template, not derived from MD. We need to:
- Write `entry.section` as the section title in col A
- Write the area type label from the template's own placeholder (or derive it from section position)

Since the template already has the correct area type labels as static text, the real fix for Bug 2 is: **do not overwrite the area type row** — just leave it as-is from the template. The bug is that the template placeholder text IS the correct area type label.

**Revised approach for Bug 2**: The area type row already has the correct label in the template. We only need to ensure we don't accidentally clear it. The current code doesn't write to it, so it should already be correct — unless the template has a `{{placeholder}}` there that needs to be cleared.

Let me reconsider: looking at the output screenshot, "■ 検索条件エリア" IS appearing correctly. The issue is only that it appears as a separate row that looks disconnected. The actual bug is just Bug 1 (empty S3).

**Final design decision**: Focus on Bug 1 (delete unused section rows). Bug 2 (area type) is already working from template static text — no code change needed for it.

#### 4. Delete unused section rows in `write_layout()`

After writing all sections with data, delete rows for unused sections **from bottom to top**:

```python
# Delete unused sections (bottom to top to avoid row shift)
unused_sections = list(_SECTION_DEFS.keys())[len(groups):]  # e.g., ["S3"] if 2 groups
for key in reversed(unused_sections):
    defn = _SECTION_DEFS[key]
    start_row = defn["title"] + row_offset
    end_row = defn["block_end"] + row_offset
    num_rows = end_row - start_row + 1
    insert_rows_safe(ws, start_row, -num_rows)  # negative = delete
```

However, `insert_rows_safe` may not support negative values. We need to use `ws.delete_rows()` wrapped in merge-safe logic.

**Alternative**: Use `merge_safe_writer.delete_rows_safe()` — add a new helper function.

#### 5. New helper: `delete_rows_safe()`

Add to `merge_safe_writer.py`:

```python
def delete_rows_safe(ws: Worksheet, row: int, count: int) -> None:
    """Delete `count` rows starting at `row`, preserving merge integrity."""
    # Snapshot merges
    # Unmerge all
    # Delete rows
    # Restore merges that don't overlap deleted range
```

---

## Revised Minimal Fix Design

After deeper analysis, the simplest correct fix is:

### For Bug 1: Clear title + area type rows for unused sections

Instead of deleting rows (which risks breaking image anchors and other sheet elements), simply clear the title cell and area type cell for unused sections:

```python
else:
    # No data for this section — clear title, area type, and all item slots
    actual_title = defn["title"] + row_offset
    actual_area_type = defn["area_type"] + row_offset  # NEW
    actual_item_start = defn["item_start"] + row_offset
    
    _set_cell(ws, actual_title, _COL("A"), None)      # NEW: clear section title
    _set_cell(ws, actual_area_type, AF, None)          # NEW: clear area type
    for i in range(defn["slots"]):
        _set_cell(ws, actual_item_start + i, AF, None)
        _set_cell(ws, actual_item_start + i, AP, None)
```

This is the minimal change: add `area_type` row to `_SECTION_DEFS` and clear it (along with the title) for unused sections.

### For Bug 2: Write area type from `entry.section`

The `entry.section` value IS the area type (e.g., "車両勢力情報入力エリア"). Write it to the area type row:

```python
_set_cell(ws, actual_area_type, AF, f"■ {area_type}")
```

Where `area_type = entry.section` (same value used as section title).

---

## Final Implementation Plan

### File: `layout_writer.py`

**Change 1**: Update `_SECTION_DEFS` to include `area_type` row numbers:

```python
_SECTION_DEFS = {
    "S1": {"title": 28, "area_type": 29, "item_start": 31, "slots": 5},
    "S2": {"title": 38, "area_type": 39, "item_start": 41, "slots": 5},
    "S3": {"title": 47, "area_type": 48, "item_start": 50, "slots": 5},
}
```

**Change 2**: Update `_write_section_items()` signature to accept `area_type_row` and `area_type`:

```python
def _write_section_items(
    ws, title_row, area_type_row, item_start_row, slots,
    section_idx, section_name, area_type, items, row_offset
) -> int:
    actual_title = title_row + row_offset
    actual_area_type = area_type_row + row_offset
    actual_item_start = item_start_row + row_offset
    n = len(items)

    _set_cell(ws, actual_title, _COL("A"), f"■ S{section_idx}: {section_name}（{n}項目）")
    _set_cell(ws, actual_area_type, AF, f"■ {area_type}" if area_type else None)
    ...
```

**Change 3**: In `write_layout()`, update the `else` branch to also clear title and area type:

```python
else:
    actual_title = defn["title"] + row_offset
    actual_area_type = defn["area_type"] + row_offset
    actual_item_start = defn["item_start"] + row_offset
    _set_cell(ws, actual_title, _COL("A"), None)
    _set_cell(ws, actual_area_type, AF, None)
    for i in range(defn["slots"]):
        _set_cell(ws, actual_item_start + i, AF, None)
        _set_cell(ws, actual_item_start + i, AP, None)
```

**Change 4**: Update the call site in `write_layout()` to pass `area_type_row` and `area_type`:

```python
section_name, items = list(groups.items())[idx - 1]
extra = _write_section_items(
    ws,
    title_row=defn["title"],
    area_type_row=defn["area_type"],   # NEW
    item_start_row=defn["item_start"],
    slots=defn["slots"],
    section_idx=idx,
    section_name=section_name,
    area_type=section_name,            # NEW: same value (area type = section name)
    items=items,
    row_offset=row_offset,
)
```

### No changes needed to other files

- `data_tables_parser.py`: `entry.section` already contains the correct area type string
- `layout_parser.py`: No changes needed
- `template.xlsx`: No changes needed (area type rows already exist in template)

---

## Correctness Properties

### P1: No empty sections rendered
**Property**: For any screen with N subsections (1 ≤ N ≤ 3) in MD 1.4, the output sheet SHALL contain exactly N section blocks with non-None title cells, and all remaining section title cells SHALL be None.

```python
# PBT: generate screens with 1, 2, or 3 subsections
# assert: count of non-None section title cells == N
```

### P2: Area type written for all rendered sections
**Property**: For every rendered section (title cell is non-None), the area type cell (title_row + 1, col AF) SHALL be non-None and start with "■ ".

```python
# PBT: generate screens with various subsection names
# assert: area_type_cell.value.startswith("■ ") for all rendered sections
```

### P3: Unused section title cells are None
**Property**: For sections beyond the N-th (unused), both the title cell (col A) and area type cell (col AF) SHALL be None.

```python
# PBT: generate screen with N < 3 subsections
# assert: title_cell.value is None for sections N+1..3
# assert: area_type_cell.value is None for sections N+1..3
```

### P4: Regression — item count preserved
**Property**: Total number of non-None item cells across all sections SHALL equal the total number of items in the input ItemList.

```python
# PBT: generate ItemList with random items across 1-3 sections
# assert: sum of non-None AF cells in item rows == len(item_list.entries)
```

---

## Test Strategy

### Unit tests in `tests/unit/test_layout_writer_section_fix.py`

1. **test_single_section_no_empty_s2_s3**: Screen with 1 subsection → S2 and S3 title cells are None
2. **test_two_sections_no_empty_s3**: Screen with 2 subsections → S3 title cell is None
3. **test_three_sections_all_rendered**: Screen with 3 subsections → all 3 title cells non-None
4. **test_area_type_written**: Area type cell written correctly for each rendered section
5. **test_area_type_cleared_for_unused**: Area type cell is None for unused sections

### Property-based tests using Hypothesis

```python
@given(st.integers(min_value=1, max_value=3))
def test_section_count_matches_groups(n_sections):
    # Generate ItemList with n_sections groups
    # Run write_layout
    # Assert exactly n_sections title cells are non-None
```
