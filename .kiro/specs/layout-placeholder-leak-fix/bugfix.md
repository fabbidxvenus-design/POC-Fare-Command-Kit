# Bugfix Requirements Document

## Introduction

Sheet `画面レイアウト` trong output XLSX vẫn còn placeholder text chưa được thay thế sau khi inject, cụ thể là `{{layout_rule}}`, `{{layout_composition}}`, `{{layout_transition}}`, `{{layout_section_title}}`, `{{layout_item_name}}`, `{{layout_item_type}}`. Nguyên nhân là `_write_s0` không track `row_offset` sau mỗi lần `_insert_and_clone`, khiến các template row tiếp theo bị tính sai vị trí. Ngoài ra, `write_layout` không cộng offset từ S0 vào base rows của S1/S2/S3.

## Bug Analysis

### Current Behavior (Defect)

1.1 WHEN `layout.functions` có nhiều hơn 1 phần tử (ví dụ 2 functions) THEN the system insert 1 extra row sau row 9, nhưng vẫn gọi `_insert_and_clone(ws, 16, ...)` cho `rule` — trong khi template row `rule` đã bị dịch lên row 17 — khiến placeholder `{{layout_rule}}` tại row 17 không bị xóa.

1.2 WHEN `layout.functions` có N phần tử (N > 1) THEN the system tính sai vị trí template row của `composition` và `transition` do không cộng offset tích lũy từ các block trước, khiến `{{layout_composition}}` và `{{layout_transition}}` còn sót lại trong output.

1.3 WHEN S0 insert thêm rows (do functions/rules/composition/transition có nhiều hơn 1 phần tử) THEN the system tính base rows của S1/S2/S3 từ `_SECTION_TEMPLATE_ROWS` hardcode mà không cộng offset từ S0, khiến `{{layout_section_title}}`, `{{layout_item_name}}`, `{{layout_item_type}}` tại các section S1/S2/S3 không bị xóa.

### Expected Behavior (Correct)

2.1 WHEN `layout.functions` có nhiều hơn 1 phần tử THEN the system SHALL track `row_offset` sau mỗi lần `_insert_and_clone` trong `_write_s0` và cộng offset tích lũy vào template row của block tiếp theo (`rule`, `composition`, `transition`), đảm bảo đúng row được ghi.

2.2 WHEN bất kỳ block nào trong S0 (functions/rules/composition/transition) insert thêm rows THEN the system SHALL tính đúng template row của tất cả block còn lại trong S0 bằng cách cộng offset tích lũy.

2.3 WHEN `_write_s0` hoàn thành THEN the system SHALL return tổng `row_offset` (số rows đã insert thêm trong S0) để `write_layout` có thể cộng vào base rows của S1/S2/S3.

2.4 WHEN `write_layout` tính `title_row` và `item_template_row` cho S1/S2/S3 THEN the system SHALL cộng `s0_row_offset` (offset từ S0) vào base rows trước khi ghi, đảm bảo không còn placeholder nào sót lại.

### Unchanged Behavior (Regression Prevention)

3.1 WHEN mỗi block trong S0 chỉ có đúng 1 phần tử (không insert extra rows) THEN the system SHALL CONTINUE TO ghi đúng vào các template rows gốc như hiện tại (row 9, 16, 22, 26).

3.2 WHEN `layout.functions`, `layout.business_rules`, `layout.screen_composition`, `layout.screen_transitions` đều rỗng THEN the system SHALL CONTINUE TO xóa placeholder tại template rows tương ứng mà không crash.

3.3 WHEN `item_list` có các entries thuộc S1/S2/S3 THEN the system SHALL CONTINUE TO ghi đúng `item_name` và `item_type` vào các rows tương ứng sau khi đã áp dụng offset.

3.4 WHEN `insert_rows_safe()` được gọi THEN the system SHALL CONTINUE TO preserve merged cells trên sheet `画面レイアウト`.

3.5 WHEN `write_layout` được gọi với `item_list=None` hoặc rỗng THEN the system SHALL CONTINUE TO xóa tất cả section template rows mà không crash.
