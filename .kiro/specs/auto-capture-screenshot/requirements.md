# Requirements Document

## Introduction

Feature `auto-capture-screenshot` tự động hóa quy trình chụp màn hình cho tool `v8_md_to_xlsx`.
Thay vì dùng ảnh tĩnh chụp tay trong `screens-v8/POC/[ScreenName]/`, tool sẽ:
1. Khởi động app React/Vite tại `.POC/frontend` (localhost:5173)
2. Đọc file MD design spec để xác định các section cần chụp và URL tương ứng
3. Tự động navigate đến từng màn hình và chụp screenshot theo layout section
4. Annotate ảnh (đánh số thứ tự, highlight vùng) theo thứ tự hiển thị trong Excel
5. Lưu ảnh đã annotate vào thư mục `screens-v8/POC/[ScreenName]/` để `image_embedder.py` inject vào XLSX

Feature này được tích hợp vào CLI hiện tại qua flag `--auto-capture` và có thể chạy độc lập.

---

## Glossary

- **Capture_Tool**: Module Python mới `capturer/` thực hiện toàn bộ quy trình auto-capture
- **App_Server**: Vite dev server của React app tại `.POC/frontend`, chạy trên `localhost:5173`
- **Mock_Server**: Node.js mock backend tại `.POC/backend/mock`, chạy trên `localhost:3010`
- **Browser_Driver**: Playwright (headless Chromium) dùng để điều khiển trình duyệt
- **MD_Parser**: Module parser hiện tại tại `parser/` đọc design spec `.md`
- **Screen_Map**: Mapping từ tên màn hình trong MD → URL path trong React app (e.g. `DriverMaster` → `/driver-master`)
- **Section**: Một khối nội dung trong MD tương ứng với 1 screenshot (S0 = overview, S1+ = từng subsection của `### 1.4`)
- **Annotator**: Sub-module trong `capturer/` dùng Pillow để vẽ số thứ tự và highlight lên ảnh
- **Screen_Dir**: Thư mục output `screens-v8/POC/[ScreenName]/` chứa các file `S*.png`
- **Login_State**: Trạng thái đã đăng nhập vào app (bypass login page)
- **Viewport**: Kích thước cửa sổ trình duyệt khi chụp (mặc định 1440×900)

---

## Requirements

### Requirement 1: Khởi động và quản lý App Server

**User Story:** As a developer, I want the tool to automatically start the frontend app if it's not running, so that I don't need to manually start servers before capturing screenshots.

#### Acceptance Criteria

1. WHEN `--auto-capture` flag được truyền vào CLI, THE Capture_Tool SHALL kiểm tra xem App_Server có đang chạy trên `localhost:5173` không bằng cách gửi HTTP GET request
2. IF App_Server chưa chạy, THEN THE Capture_Tool SHALL khởi động Vite dev server bằng lệnh `npm run dev` trong thư mục `.POC/frontend` như một subprocess
3. WHEN App_Server được khởi động bởi Capture_Tool, THE Capture_Tool SHALL chờ tối đa 30 giây cho đến khi `localhost:5173` trả về HTTP 200
4. IF App_Server không sẵn sàng sau 30 giây, THEN THE Capture_Tool SHALL dừng subprocess và raise `ServerStartupError` với thông báo mô tả lỗi
5. WHEN App_Server đã chạy sẵn (không do Capture_Tool khởi động), THE Capture_Tool SHALL sử dụng server đó mà không khởi động thêm
6. WHEN quá trình capture hoàn tất, THE Capture_Tool SHALL chỉ dừng App_Server nếu Capture_Tool đã khởi động nó (không dừng server do user tự chạy)

---

### Requirement 2: Đọc Screen Map từ MD và config

**User Story:** As a developer, I want the tool to automatically determine which URL to navigate to for each screen, so that I don't need to manually configure URL mappings.

#### Acceptance Criteria

1. THE Capture_Tool SHALL đọc Screen_Map từ file config `capturer/screen_map.yaml` với format `ScreenName: /url-path`
2. WHEN một MD file được xử lý, THE Capture_Tool SHALL trích xuất tên màn hình từ metadata `**画面ID**` hoặc tên file MD (e.g. `DriverMaster-基本設計_v2.md` → `DriverMaster`)
3. WHEN tên màn hình được xác định, THE Capture_Tool SHALL tra cứu URL path trong Screen_Map
4. IF tên màn hình không có trong Screen_Map, THEN THE Capture_Tool SHALL log warning và bỏ qua màn hình đó (không raise exception)
5. THE screen_map.yaml SHALL chứa mapping cho tất cả 6 màn hình POC hiện tại: `DriverMaster`, `TokuisakiMaster`, `KeyboardInvoiceRegistration`, `OkurijoHaisyaEdit`, `InvoiceTableRegistration`, `InvoiceRegistration`

---

### Requirement 3: Xác định các Section cần chụp từ MD

**User Story:** As a developer, I want the tool to read the MD spec to know exactly which sections need screenshots, so that captured images match the Excel layout sections.

#### Acceptance Criteria

1. THE Capture_Tool SHALL tái sử dụng MD_Parser hiện tại để parse design spec và trích xuất danh sách sections từ `### 1.4 表示項目`
2. WHEN MD được parse, THE Capture_Tool SHALL tạo danh sách capture jobs: `[{index: 0, name: "overview", scroll_hint: None}, {index: 1, name: section_name, scroll_hint: "search"}, ...]`
3. THE Capture_Tool SHALL luôn tạo S0 (overview = full page screenshot) là job đầu tiên
4. WHEN số sections trong MD là N, THE Capture_Tool SHALL tạo N+1 capture jobs (S0 + S1..SN)
5. THE Capture_Tool SHALL đặt tên file output theo convention: `S0-overview.png`, `S{n}-{section_slug}.png` (slug = tên section viết thường, khoảng trắng → gạch ngang)

---

### Requirement 4: Tự động navigate và chụp màn hình

**User Story:** As a developer, I want the tool to automatically navigate to each screen section and capture a screenshot, so that screenshots are always up-to-date with the actual app UI.

#### Acceptance Criteria

1. THE Capture_Tool SHALL sử dụng Playwright với headless Chromium để điều khiển trình duyệt
2. WHEN Browser_Driver khởi động, THE Capture_Tool SHALL set Viewport thành 1440×900 pixels
3. WHEN capture bắt đầu, THE Capture_Tool SHALL thực hiện Login_State bằng cách điền credentials mặc định (`admin`/`admin`) vào login form và submit
4. WHEN Login_State thành công, THE Capture_Tool SHALL navigate đến URL path của màn hình cần chụp
5. WHEN trang đã load xong (network idle ≤ 500ms), THE Capture_Tool SHALL chụp S0 full-page screenshot
6. WHEN chụp S1+ sections, THE Capture_Tool SHALL scroll đến vùng tương ứng dựa trên `scroll_hint` (e.g. `search` → scroll đến element có class `search-panel`, `grid` → scroll đến data grid)
7. WHEN scroll đến vùng target, THE Capture_Tool SHALL chờ 500ms trước khi chụp để animation hoàn tất
8. IF một section không tìm thấy scroll target, THEN THE Capture_Tool SHALL chụp viewport hiện tại và log warning
9. THE Capture_Tool SHALL lưu mỗi screenshot vào `Screen_Dir/{ScreenName}/` với tên file theo convention từ Requirement 3

---

### Requirement 5: Annotate ảnh theo thứ tự Excel

**User Story:** As a developer, I want captured screenshots to be annotated so that reviewers can see the overall screen layout and cross-reference item numbers with the Excel spec document.

#### Acceptance Criteria

**S0-overview annotation:**

1. WHEN S0 full-page screenshot được chụp, THE Annotator SHALL xác định vùng hiển thị (bounding box) của từng section được liệt kê trong `### 1.4 表示項目` trên màn hình
2. THE Annotator SHALL vẽ bounding box bao quanh vùng hiển thị của từng section, sử dụng màu sắc khác nhau cho mỗi section theo palette cố định, với độ dày đường viền 2px
3. THE Annotator SHALL vẽ label tên section (e.g. "検索条件", "一覧") tại góc trên trái của bounding box tương ứng
4. THE Annotator SHALL sử dụng palette màu cố định (e.g. `["#E63946", "#2A9D8F", "#E9C46A", "#F4A261", "#457B9D", "#6A4C93"]`) và lặp lại nếu số sections vượt quá số màu trong palette

**S1+ section annotation:**

5. WHEN một screenshot được chụp cho section Sn (n ≥ 1), THE Annotator SHALL đọc danh sách items từ MD_Parser cho section đó theo đúng thứ tự liệt kê trong `### 1.4`
6. THE Annotator SHALL vẽ số thứ tự (1, 2, 3...) tại vị trí tương đối của từng item trên ảnh, với thứ tự khớp với thứ tự hiển thị trong Excel layout
7. THE Annotator SHALL vẽ số thứ tự với font size 14px, màu trắng, nền đỏ (#FF0000), hình tròn có đường kính 24px
8. IF số items trong section > 20, THEN THE Annotator SHALL chỉ annotate 20 items đầu tiên và thêm text "..." ở cuối

**Chung:**

9. THE Annotator SHALL lưu ảnh đã annotate đè lên file screenshot gốc (in-place)
10. WHERE annotation bị tắt (flag `--no-annotate`), THE Capture_Tool SHALL lưu ảnh gốc không có annotation

---

### Requirement 6: Tích hợp vào CLI

**User Story:** As a developer, I want to trigger auto-capture via CLI flags, so that I can use it as part of the existing workflow.

#### Acceptance Criteria

1. THE CLI SHALL hỗ trợ flag `--auto-capture` để kích hoạt tính năng auto-capture thay vì dùng ảnh tĩnh
2. WHEN `--auto-capture` được dùng cùng `--screen-dir`, THE CLI SHALL ưu tiên `--auto-capture` và bỏ qua `--screen-dir`
3. WHEN `--auto-capture` hoàn tất, THE CLI SHALL tự động set `screen_dir` trỏ đến thư mục vừa capture và tiếp tục pipeline inject ảnh vào XLSX
4. THE CLI SHALL hỗ trợ flag `--app-dir` (default: `d:\scripts\.POC\frontend`) để chỉ định thư mục frontend app
5. THE CLI SHALL hỗ trợ flag `--capture-only` để chỉ chụp ảnh mà không generate XLSX
6. IF `--auto-capture` được dùng nhưng Playwright không được cài, THEN THE CLI SHALL in hướng dẫn cài đặt (`pip install playwright && playwright install chromium`) và exit với code 1
7. THE CLI SHALL hỗ trợ flag `--no-annotate` để bỏ qua bước annotation

---

### Requirement 7: Xử lý lỗi và retry

**User Story:** As a developer, I want the tool to handle failures gracefully and retry transient errors, so that flaky network or rendering issues don't break the entire capture run.

#### Acceptance Criteria

1. WHEN một screenshot thất bại do timeout hoặc network error, THE Capture_Tool SHALL retry tối đa 3 lần với delay 2 giây giữa các lần
2. IF tất cả 3 lần retry đều thất bại, THEN THE Capture_Tool SHALL log error và tiếp tục với section tiếp theo (không dừng toàn bộ run)
3. WHEN toàn bộ capture run hoàn tất, THE Capture_Tool SHALL in summary report: tổng số sections, số thành công, số thất bại, danh sách sections thất bại
4. IF tất cả sections của một màn hình đều thất bại, THEN THE Capture_Tool SHALL raise `CaptureRunError` và không tiếp tục pipeline XLSX
5. WHEN Browser_Driver gặp lỗi không phục hồi được, THE Capture_Tool SHALL đóng browser và giải phóng tài nguyên trước khi raise exception

---

### Requirement 8: Chạy độc lập (standalone mode)

**User Story:** As a developer, I want to run the capture tool independently without generating XLSX, so that I can update screenshots separately from the document generation workflow.

#### Acceptance Criteria

1. THE Capture_Tool SHALL có thể chạy như một script độc lập: `python -m capturer <md_path> [--app-dir PATH] [--out-dir PATH]`
2. WHEN chạy standalone, THE Capture_Tool SHALL output ảnh vào `--out-dir` (default: `screens-v8/POC/{ScreenName}/`)
3. THE Capture_Tool SHALL hỗ trợ batch mode: `python -m capturer --all` để capture tất cả MD files trong `design-specs/`
4. WHEN batch mode, THE Capture_Tool SHALL xử lý từng MD file tuần tự và in progress: `[1/6] Capturing DriverMaster...`
5. THE Capture_Tool SHALL hỗ trợ flag `--force` để overwrite ảnh đã tồn tại (mặc định: bỏ qua nếu ảnh đã có và mới hơn MD file)
