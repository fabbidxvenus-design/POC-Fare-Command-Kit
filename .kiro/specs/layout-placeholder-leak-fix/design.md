# layout-placeholder-leak-fix Bugfix Design

## Overview

Sheet `画面レイアウト` trong output XLSX còn sót placeholder text (`{{layout_rule}}`, `{{layout_composition}}`, `{{layout_transition}}`, `{{layout_section_title}}`, `{{layout_item_name}}`, `{{layout_item_type}}`) sau khi inject. Nguyên nhân gốc rễ là hai lỗi tích lũy offset:

1. `_write_s0` không track `row_offset` sau mỗi `_insert_and_clone`, nên các block tiếp theo (rule, composition, transition) vẫn dùng hardcoded template row thay vì row đã bị dịch chuyển.
2. `write_layout` không cộng offset từ S0 vào base rows của S1/S2/S3, nên các section title/item rows cũng bị tính sai.

Fix approach: thay đổi `_write_s0` để track và return tổng `row_offset`, sau đó `write_layout` cộng giá trị đó vào `_SECTION_TEMPLATE_ROWS` trước khi ghi S1/S2/S3.

## Glossary

- **Bug_Condition (C)**: Điều kiện kích hoạt bug — khi bất kỳ block nào trong S0 (functions/rules/composition/transitions) có nhiều hơn 1 phần tử, khiến `insert_rows_safe` dịch chuyển các template rows phía dưới.
- **Property (P)**: Hành vi đúng — sau khi `write_layout` hoàn thành, không còn bất kỳ chuỗi `{{layout_*}}` nào trong sheet `画面レイアウト`.
- **Preservation**: Hành vi hiện tại đúng với input 1 phần tử mỗi block — phải tiếp tục hoạt động đúng sau fix.
- **`_write_s0`**: Hàm trong `layout_writer.py` điền S0 overview block (rows 4–26 trong template gốc).
- **`write_layout`**: Hàm public trong `layout_writer.py` điều phối toàn bộ sheet `画面レイアウト`.
- **`_insert_and_clone`**: Helper insert N-1 rows sau template_row, clone styles, ghi values. Returns last row written.
- **`row_offset`**: Số rows đã được insert thêm (ngoài template rows gốc) tính đến thời điểm hiện tại.
- **`_S0_TEMPLATE_ROWS`**: Dict hardcode template row của 4 blocks trong S0: `{"function": 9, "rule": 16, "composition": 22, "transition": 26}`.
- **`_SECTION_TEMPLATE_ROWS`**: Dict hardcode template rows của S1/S2/S3: `{"S1": (28, 30, 31), "S2": (38, 40, 41), "S3": (90, 92, 93)}`.

## Bug Details

### Bug Condition

Bug xảy ra khi bất kỳ block nào trong S0 có nhiều hơn 1 phần tử. `_insert_and_clone` gọi `insert_rows_safe` để chèn thêm rows, dịch chuyển tất cả rows phía dưới lên. Nhưng `_write_s0` không cập nhật template row cho các block tiếp theo, và `write_layout` không cộng tổng offset vào S1/S2/S3.

**Formal Specification:**
```
FUNCTION isBugCondition(layout)
  INPUT: layout of type Layout
  OUTPUT: boolean

  total_extra_rows = (len(layout.functions) - 1 if layout.functions else 0)
                   + (len(layout.business_rules) - 1 if layout.business_rules else 0)
                   + (len(layout.screen_composition) - 1 if layout.screen_composition else 0)
                   + (len(layout.screen_transitions) - 1 if layout.screen_transitions else 0)

  RETURN total_extra_rows > 0
END FUNCTION
```

### Examples

- `layout.functions = ["F1", "F2"]` → insert 1 row sau row 9 → rule template bị dịch lên row 17, nhưng code vẫn ghi vào row 16 → `{{layout_rule}}` tại row 17 không bị xóa.
- `layout.functions = ["F1", "F2", "F3"]` → insert 2 rows → rule template tại row 18, composition tại row 25, transition tại row 29 — tất cả đều bị bỏ qua.
- `layout.functions = ["F1", "F2"]` + `item_list` có S1 entries → S1 title row đáng lẽ phải ở row 29 (28+1) nhưng code ghi vào row 28 → `{{layout_section_title}}` tại row 29 không bị xóa.
- `layout.functions = []` (empty) → không insert extra rows → offset = 0 → không có bug (edge case, hành vi đúng).

## Expected Behavior

### Preservation Requirements

**Unchanged Behaviors:**
- Khi tất cả blocks trong S0 chỉ có đúng 1 phần tử, offset = 0, các template rows gốc (9, 16, 22, 26, 28, 38, 90) phải được ghi đúng như hiện tại.
- Khi `layout.functions`, `layout.business_rules`, `layout.screen_composition`, `layout.screen_transitions` đều rỗng, code phải xóa placeholder tại template rows tương ứng mà không crash.
- Mouse clicks và các tương tác khác với workbook không bị ảnh hưởng (đây là pure data injection, không có UI state).
- Merged cells trên sheet `画面レイアウト` phải được preserve sau khi insert rows (đã được đảm bảo bởi `insert_rows_safe`).
- `write_layout` với `item_list=None` hoặc rỗng phải tiếp tục xóa section template rows mà không crash.

**Scope:**
Tất cả input KHÔNG kích hoạt bug condition (tức là mỗi block có đúng 0 hoặc 1 phần tử) phải hoàn toàn không bị ảnh hưởng bởi fix này.

## Hypothesized Root Cause

Dựa trên phân tích code, nguyên nhân gốc rễ là:

1. **`_write_s0` không accumulate offset**: Sau mỗi `_insert_and_clone`, số rows được insert không được cộng vào biến offset. Các lần gọi tiếp theo vẫn dùng `_S0_TEMPLATE_ROWS["rule"]` = 16, `_S0_TEMPLATE_ROWS["composition"]` = 22, v.v. — tất cả đều là hardcoded values không phản ánh trạng thái thực tế của sheet.

2. **`_write_s0` không return offset**: Hàm có return type `None`, nên `write_layout` không có cách nào biết S0 đã insert bao nhiêu rows.

3. **`write_layout` không cộng S0 offset vào S1/S2/S3**: Dòng `_write_s0(ws, layout, screen_name_jp)` không capture return value. Khi tính `title_row = base_title + row_offset` cho S1/S2/S3, `row_offset` chỉ track offset từ các sections trước đó (S1, S2) chứ không bao gồm offset từ S0.

4. **`_insert_and_clone` return value bị bỏ qua trong `_write_s0`**: Hàm đã return `last_row` nhưng `_write_s0` không dùng giá trị này để tính offset.

## Correctness Properties

Property 1: Bug Condition - S0 Blocks Written to Correct Shifted Rows

_For any_ `Layout` where `isBugCondition(layout)` is true (at least one S0 block has more than 1 element), the fixed `_write_s0` function SHALL write all block values to the correct shifted rows such that no `{{layout_rule}}`, `{{layout_composition}}`, or `{{layout_transition}}` placeholder strings remain in the worksheet after the call.

**Validates: Requirements 2.1, 2.2**

Property 2: Preservation - Single-Element and Empty Layouts Unchanged

_For any_ `Layout` where `isBugCondition(layout)` is false (all blocks have 0 or 1 elements), the fixed `_write_s0` and `write_layout` SHALL produce exactly the same cell values as the original code, preserving all existing behavior for non-buggy inputs.

**Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5**

## Fix Implementation

### Changes Required

Assuming root cause analysis is correct:

**File**: `claude-kit-export/v8_md_to_xlsx/injector/sheet_writers/layout_writer.py`

**Function**: `_write_s0`

**Specific Changes**:

1. **Change return type from `None` to `int`**: `_write_s0` phải return tổng số rows đã insert thêm trong S0.

2. **Track `row_offset` sau mỗi `_insert_and_clone`**: Tính số rows được insert bởi mỗi block = `max(0, len(items) - 1)`. Cộng vào biến `s0_offset` tích lũy.

3. **Cộng `s0_offset` vào template row của mỗi block tiếp theo**: Trước khi gọi `_insert_and_clone` cho rule/composition/transition, cộng `s0_offset` hiện tại vào `_S0_TEMPLATE_ROWS[block]`.

4. **Return `s0_offset`** ở cuối hàm.

5. **Trong `write_layout`**: Capture return value của `_write_s0` vào `s0_row_offset`. Khi tính `base_title`, `base_item` cho S1/S2/S3, cộng `s0_row_offset` vào trước khi cộng `row_offset` từ các sections trước.

**Pseudocode cho `_write_s0` sau fix:**
```
FUNCTION _write_s0(ws, layout, screen_name_jp) -> int:
  s0_offset = 0

  # Section title (row 4 — không bị dịch chuyển bởi S0 inserts)
  _set_cell(ws, 4, COL_A, "■ S0: 画面全体レイアウト")

  # Overview (row 6 — không bị dịch chuyển)
  _set_cell(ws, 6, AF, overview_text)

  # Functions — template row 9
  functions = [...]
  _insert_and_clone(ws, 9 + s0_offset, functions, AG)
  s0_offset += max(0, len(functions) - 1)

  # Rules — template row 16 + s0_offset
  rules = [...]
  _insert_and_clone(ws, 16 + s0_offset, rules, AG)
  s0_offset += max(0, len(rules) - 1)

  # Composition — template row 22 + s0_offset
  comps = [...]
  _insert_and_clone(ws, 22 + s0_offset, comps, AG)
  s0_offset += max(0, len(comps) - 1)

  # Transitions — template row 26 + s0_offset
  trans = [...]
  _insert_and_clone(ws, 26 + s0_offset, trans, AG)
  s0_offset += max(0, len(trans) - 1)

  RETURN s0_offset
END FUNCTION
```

**Pseudocode cho `write_layout` sau fix:**
```
s0_row_offset = _write_s0(ws, layout, screen_name_jp)

# Khi tính rows cho S1/S2/S3:
base_title, base_header, base_item = _SECTION_TEMPLATE_ROWS[key]
title_row = base_title + s0_row_offset + row_offset
item_template_row = base_item + s0_row_offset + row_offset
```

## Testing Strategy

### Validation Approach

Testing theo hai phase: (1) chạy exploratory tests trên code CHƯA fix để xác nhận bug và root cause; (2) sau khi fix, chạy fix-checking và preservation-checking tests.

### Exploratory Bug Condition Checking

**Goal**: Surface counterexamples chứng minh bug TRƯỚC khi implement fix. Xác nhận hoặc bác bỏ root cause analysis.

**Test Plan**: Tạo một worksheet giả (openpyxl Workbook in-memory) với placeholder values tại các template rows. Gọi `_write_s0` với Layout có nhiều hơn 1 function. Assert rằng placeholder `{{layout_rule}}` tại row 17 vẫn còn (chứng minh bug). Sau đó kiểm tra row 16 để thấy code đã ghi nhầm vào đó.

**Test Cases**:
1. **Multi-function S0 test**: `layout.functions = ["F1", "F2"]` → assert `{{layout_rule}}` còn tại row 17 (will fail on unfixed code = bug confirmed)
2. **Multi-function + multi-rule test**: `layout.functions = ["F1", "F2"]`, `layout.business_rules = ["R1", "R2"]` → assert `{{layout_composition}}` còn tại row 24 (will fail on unfixed code)
3. **S0 offset not propagated to S1**: `layout.functions = ["F1", "F2"]` + item_list → assert `{{layout_section_title}}` còn tại row 29 (will fail on unfixed code)
4. **Single-element baseline**: `layout.functions = ["F1"]` → assert không còn placeholder tại row 16 (should pass even on unfixed code — baseline)

**Expected Counterexamples**:
- Placeholder strings vẫn còn trong cells sau khi `_write_s0` hoàn thành
- Possible causes: template row không được cộng offset, return value bị bỏ qua, s0_offset không được propagate

### Fix Checking

**Goal**: Verify rằng với tất cả input kích hoạt bug condition, fixed function produce expected behavior.

**Pseudocode:**
```
FOR ALL layout WHERE isBugCondition(layout) DO
  ws = fresh_worksheet_with_placeholders()
  _write_s0(ws, layout, "テスト画面")
  FOR ALL placeholder IN ["{{layout_rule}}", "{{layout_composition}}", "{{layout_transition}}"] DO
    ASSERT placeholder NOT IN all_cell_values(ws)
  END FOR
END FOR
```

### Preservation Checking

**Goal**: Verify rằng với tất cả input KHÔNG kích hoạt bug condition, fixed function produce kết quả giống original.

**Pseudocode:**
```
FOR ALL layout WHERE NOT isBugCondition(layout) DO
  ws_original = fresh_worksheet_with_placeholders()
  ws_fixed = fresh_worksheet_with_placeholders()
  _write_s0_original(ws_original, layout, "テスト画面")
  _write_s0_fixed(ws_fixed, layout, "テスト画面")
  ASSERT cell_values(ws_original) == cell_values(ws_fixed)
END FOR
```

**Testing Approach**: Property-based testing được khuyến nghị cho preservation checking vì:
- Tự động generate nhiều test cases với các combination khác nhau của empty/single-element blocks
- Catch edge cases mà manual tests có thể bỏ sót
- Đảm bảo mạnh mẽ rằng hành vi không thay đổi với tất cả non-buggy inputs

**Test Plan**: Quan sát hành vi trên UNFIXED code với single-element layouts, sau đó viết property-based tests capture hành vi đó.

**Test Cases**:
1. **Single-element preservation**: Verify layout với 1 function, 1 rule, 1 composition, 1 transition ghi đúng vào rows 9, 16, 22, 26 sau fix
2. **Empty block preservation**: Verify layout với tất cả blocks rỗng xóa placeholders đúng sau fix
3. **item_list=None preservation**: Verify `write_layout` với `item_list=None` không crash và xóa section rows đúng
4. **Merged cells preservation**: Verify số lượng merged cells không thay đổi sau khi insert rows

### Unit Tests

- Test `_write_s0` với 2 functions → verify rule được ghi vào row 17 (shifted), không còn placeholder
- Test `_write_s0` với N functions + M rules → verify composition row = 22 + (N-1) + (M-1)
- Test `_write_s0` return value = tổng extra rows inserted
- Test `write_layout` với multi-function layout + item_list → verify S1 title row = 28 + s0_offset

### Property-Based Tests

- Generate random `Layout` với `isBugCondition = True` → verify không còn `{{layout_*}}` placeholder nào trong sheet sau `write_layout`
- Generate random `Layout` với `isBugCondition = False` → verify cell values giống nhau giữa original và fixed code
- Generate random số lượng items cho mỗi block → verify tổng offset = sum(max(0, len(block)-1) for block in blocks)

### Integration Tests

- Test full `write_layout` với Layout có 3 functions, 2 rules, 2 compositions, 1 transition + ItemList có 2 sections → verify không còn placeholder nào trong toàn bộ sheet
- Test switching giữa layouts có số lượng items khác nhau → verify sheet luôn clean
- Test với template.xlsx thực tế (nếu có trong test fixtures) → verify output workbook không có placeholder leaks
