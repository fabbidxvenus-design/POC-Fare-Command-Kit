# Bugfix Requirements Document

## Introduction

Pipeline CLI có chức năng auto-capture screenshots và annotate các section/field trên màn hình. Hiện tại có vấn đề nghiêm trọng với field annotation:

**Vấn đề chính**: Các numbered circles (1, 2, 3...) trên section screenshots được đặt ở vị trí hardcoded (phân bố đều theo toán học) thay vì query DOM để lấy vị trí thực tế của từng field/input element. Điều này khiến annotation không khớp với vị trí field thực tế trên screenshot.

**Note**: S0 bbox annotation tương đối ok (tỉ lệ khớp cao), không phải vấn đề ưu tiên.

Bug này ảnh hưởng nghiêm trọng đến tính chính xác của documentation trong file XLSX output, khiến người đọc không thể đối chiếu chính xác giữa numbered circles và field thực tế trên screenshot.

## Bug Analysis

### Current Behavior (Defect)

**Field Annotation trên Section Screenshots (Vấn đề chính)**

1.1 WHEN annotator vẽ numbered circles trên section images (via `annotate_section()`) THEN vị trí y-coordinate được tính bằng công thức hardcoded: `y = step * (i + 1)` với `step = h // (n_items + 1)`

1.2 WHEN section có nhiều items với chiều cao khác nhau (ví dụ: input field, textarea, button) THEN numbered circles được phân bố đều theo toán học thay vì đặt ở vị trí thực tế của từng field

1.3 WHEN section có layout phức tạp (multi-column, nested groups) THEN numbered circles không align với vị trí field thực tế, gây khó khăn cho việc đối chiếu

1.4 WHEN hệ thống không query DOM để lấy bounding rectangle của từng field element THEN không có thông tin chính xác về vị trí thực tế của field trên screenshot

### Expected Behavior (Correct)

**Field Annotation trên Section Screenshots (Vấn đề chính)**

2.1 WHEN annotator vẽ numbered circles trên section images THEN hệ thống SHALL query DOM để lấy bounding rectangle của từng field/item element

2.2 WHEN section có items với chiều cao khác nhau THEN numbered circles SHALL được đặt ở vị trí center (hoặc top-left) của từng field element thực tế dựa trên DOM coordinates

2.3 WHEN section có layout phức tạp THEN numbered circles SHALL align chính xác với visual position của từng field trên screenshot

2.4 WHEN user nhìn vào section screenshot trong XLSX THEN numbered circles SHALL khớp chính xác với vị trí của field tương ứng, giúp đối chiếu dễ dàng

### Unchanged Behavior (Regression Prevention)

**1. Capture Pipeline Flow**

3.1 WHEN pipeline chạy với `--auto-capture` flag THEN hệ thống SHALL CONTINUE TO execute full capture flow: login → navigate → setup → collect bbox → capture S1..SN → capture S0

3.2 WHEN capturer không tìm thấy bbox cho một section THEN hệ thống SHALL CONTINUE TO log warning và fallback về viewport screenshot

3.3 WHEN annotate step bị disable (via `--no-annotate` flag) THEN hệ thống SHALL CONTINUE TO skip annotation và chỉ capture raw screenshots

**2. Annotation Visual Style**

3.4 WHEN annotator vẽ numbered circles trên section images THEN hệ thống SHALL CONTINUE TO sử dụng red circles (#FF0000) với white text (#FFFFFF)

3.5 WHEN annotation hoàn tất THEN hệ thống SHALL CONTINUE TO save annotated images in-place (overwrite original screenshots)

**3. S0 Overview Bbox Annotation (Tương đối ok, giữ nguyên)**

3.6 WHEN annotator vẽ bbox rectangles trên S0 overview THEN hệ thống SHALL CONTINUE TO sử dụng colored borders từ PALETTE với section labels

3.7 WHEN capturer thu thập section bboxes từ DOM THEN hệ thống SHALL CONTINUE TO sử dụng CSS selector hoặc fuzzy text matching (tỉ lệ khớp hiện tại tương đối cao)

**4. XLSX Embedding**

3.8 WHEN injector embeds screenshots vào sheet "画面レイアウト" THEN hệ thống SHALL CONTINUE TO sử dụng section_anchors từ layout_writer để position images

3.9 WHEN S0 overview được embed THEN image SHALL CONTINUE TO anchor tại col B, row 6 với max height 420px

3.10 WHEN section screenshots được embed THEN images SHALL CONTINUE TO anchor tại title_row của mỗi section với height = (count + 4) rows × 20px
