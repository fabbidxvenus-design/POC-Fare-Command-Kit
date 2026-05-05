# Implementation Plan: auto-capture-screenshot

## Overview

Tạo package `capturer/` trong `claude-kit-export/v8_md_to_xlsx/`, tích hợp vào `cli.py` hiện tại. Dùng Playwright (headless Chromium) để chụp ảnh, Pillow để annotate, tái sử dụng `parser/` hiện có.

## Tasks

- [x] 1. Tạo package skeleton và data models
  - Tạo `capturer/__init__.py` với stub `capture_screen()`
  - Tạo `capturer/models.py` với 3 dataclasses: `SectionCapturePlan`, `SectionBBox`, `CaptureResult`
  - Tạo `capturer/screen_map.yaml` với 6 màn hình POC
  - Tạo `capturer/exceptions.py` với `CaptureError`, `ServerStartupError`, `CaptureRunError`, `ScreenNotFoundError`
  - Cập nhật `requirements.txt`: thêm `playwright`, `pillow`, `pyyaml`
  - _Requirements: 2.5, 3.5, 8.1_

- [x] 2. Implement MDSectionReader
  - [x] 2.1 Implement `capturer/md_section_reader.py`
    - Class `MDSectionReader` với method `read(md_path) -> List[SectionCapturePlan]`
    - Tái sử dụng `parse_md()` từ `parser/md_parser.py` và `parse_screen_composition()` từ `parser/layout_parser.py`
    - `_extract_screen_name()`: lấy từ metadata hoặc tên file
    - `_build_scroll_selector()`: keyword mapping (検索 → `.search-panel`, v.v.)
    - `_slugify()`: chuyển tên section → `s{n}-[a-z0-9-]+`
    - Luôn tạo S0 overview là phần tử đầu tiên
    - _Requirements: 2.2, 2.3, 3.1, 3.2, 3.3, 3.4, 3.5_

  - [x] 2.2 Write property test: N sections → N+1 plans (Property 1)
    - **Property 1: Số capture plans = số sections + 1**
    - **Validates: Requirements 3.2, 3.3, 3.4**
    - File: `tests/capturer/test_md_section_reader.py`
    - Dùng `@given(sections=st.lists(...))` với Hypothesis

  - [x] 2.3 Write property test: filename slug hợp lệ (Property 5)
    - **Property 5: Filename slug hợp lệ pattern `s{n}-[a-z0-9-]+`**
    - **Validates: Requirements 3.5**
    - File: `tests/capturer/test_md_section_reader.py`

  - [x] 2.4 Write property test: screen name resolution nhất quán (Property 6)
    - **Property 6: Screen name resolution nhất quán**
    - **Validates: Requirements 2.2, 2.3, 2.4**
    - File: `tests/capturer/test_md_section_reader.py`

- [x] 3. Implement Annotator
  - [x] 3.1 Implement `capturer/annotator.py`
    - Class `Annotator` với `annotate_overview(img_path, section_bboxes)` và `annotate_section(img_path, items)`
    - `_draw_bbox()`: vẽ rectangle + label, màu từ `PALETTE`, border 2px
    - `_draw_circle_number()`: hình tròn đỏ 24px, số trắng font 14px
    - `annotate_section()` giới hạn tối đa `MAX_ITEMS = 20`
    - In-place: overwrite `img_path`
    - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.6, 5.7, 5.8, 5.9_

  - [x] 3.2 Write property test: annotation không thay đổi kích thước ảnh (Property 2)
    - **Property 2: Annotation không thay đổi kích thước ảnh**
    - **Validates: Requirements 5.2, 5.6, 5.9**
    - File: `tests/capturer/test_annotator.py`
    - Dùng `@given(width=st.integers(100, 2000), height=st.integers(100, 2000), ...)`

  - [x] 3.3 Write property test: số bbox trong S0 = số sections (Property 3)
    - **Property 3: Số bbox trong S0 annotation = số sections**
    - **Validates: Requirements 5.1, 5.2, 5.4**
    - File: `tests/capturer/test_annotator.py`

  - [x] 3.4 Write property test: số numbered circles ≤ min(item_count, 20) (Property 4)
    - **Property 4: Số numbered circles ≤ min(item_count, 20)**
    - **Validates: Requirements 5.6, 5.8**
    - File: `tests/capturer/test_annotator.py`

- [x] 4. Checkpoint — Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 5. Implement ServerManager
  - [x] 5.1 Implement `capturer/server_manager.py`
    - Class `ServerManager(app_dir, vite_port=5173, mock_port=3010)`
    - `is_running(port)`: HTTP GET → True nếu 200
    - `start()`: khởi động Vite subprocess, chờ tối đa 30s, raise `ServerStartupError` nếu timeout
    - `stop()`: chỉ dừng server do `_started_by_us = True`
    - Context manager `__enter__`/`__exit__`
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6_

  - [x] 5.2 Write property test: server lifecycle (Property 7)
    - **Property 7: Server lifecycle — chỉ dừng server do tool khởi động**
    - **Validates: Requirements 1.5, 1.6**
    - File: `tests/capturer/test_server_manager.py`
    - Mock subprocess, verify `stop()` không terminate process khi `_started_by_us = False`

  - [x] 5.3 Write unit tests for ServerManager
    - Test `is_running()` với mock HTTP responses
    - Test `start()` timeout sau 30s → `ServerStartupError`
    - File: `tests/capturer/test_server_manager.py`
    - _Requirements: 1.3, 1.4_

- [x] 6. Implement BrowserDriver
  - [x] 6.1 Implement `capturer/browser_driver.py`
    - Class `BrowserDriver` với viewport 1440×900
    - `start()` / `stop()`: khởi động/đóng Playwright headless Chromium
    - `login(base_url, username="admin", password="admin")`
    - `navigate(url)`: chờ networkidle ≤ 500ms
    - `screenshot(path, full_page=True)`
    - `scroll_to(selector) -> bool`
    - `find_section_bbox(selector) -> BBox | None`: dùng `page.evaluate()` + `getBoundingClientRect()`
    - Context manager `__enter__`/`__exit__`
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.7, 4.8_

  - [x] 6.2 Write unit tests for BrowserDriver
    - Mock Playwright, verify navigate/screenshot sequence
    - Test `scroll_to()` trả về False khi element không tồn tại
    - Test `find_section_bbox()` fallback khi selector không khớp
    - File: `tests/capturer/test_browser_driver.py`
    - _Requirements: 4.6, 4.8_

- [x] 7. Implement CaptureOrchestrator
  - [x] 7.1 Implement `capturer/orchestrator.py`
    - Class `CaptureOrchestrator(server_manager, browser_driver, reader, annotator, screen_map)`
    - `run(md_path, out_dir, annotate=True, force=False) -> CaptureResult`
    - `_capture_with_retry(plan, out_path) -> bool`: retry tối đa 3 lần, delay 2s
    - `_print_summary(result)`: in tổng số, thành công, thất bại
    - Raise `CaptureRunError` nếu tất cả sections thất bại
    - Graceful degradation: lỗi một section không dừng run
    - _Requirements: 4.9, 7.1, 7.2, 7.3, 7.4, 7.5_

  - [x] 7.2 Write property test: retry không vượt quá 3 lần (Property 8)
    - **Property 8: Retry không vượt quá 3 lần**
    - **Validates: Requirements 7.1, 7.2**
    - File: `tests/capturer/test_orchestrator.py`
    - Dùng `@given(fail_count=st.integers(1, 10))`

  - [x] 7.3 Write unit tests for CaptureOrchestrator
    - Mock tất cả dependencies, verify flow và error handling
    - Test `force=False` bỏ qua ảnh đã tồn tại
    - Test `CaptureRunError` khi tất cả sections thất bại
    - File: `tests/capturer/test_orchestrator.py`
    - _Requirements: 7.3, 7.4, 8.5_

- [x] 8. Checkpoint — Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 9. Wire public API và standalone mode
  - [x] 9.1 Implement `capturer/__init__.py` — public API `capture_screen()`
    - Khởi tạo tất cả dependencies, load `screen_map.yaml`, gọi `CaptureOrchestrator.run()`
    - _Requirements: 8.1_

  - [x] 9.2 Implement `capturer/__main__.py` — standalone CLI
    - `python -m capturer <md_path> [--app-dir PATH] [--out-dir PATH] [--force]`
    - `python -m capturer --all`: batch mode, xử lý tất cả MD trong `design-specs/`
    - In progress: `[1/6] Capturing DriverMaster...`
    - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5_

- [x] 10. Tích hợp vào cli.py
  - Thêm 4 flags vào `parse_args()`: `--auto-capture`, `--app-dir`, `--capture-only`, `--no-annotate`
  - Thêm logic trong `main()`: kiểm tra Playwright, gọi `capture_screen()`, set `args.screen_dir`
  - `--auto-capture` override `--screen-dir` nếu cả hai được truyền
  - Print hướng dẫn cài đặt nếu Playwright chưa cài, exit code 1
  - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5, 6.6, 6.7_

  - [x] 10.1 Write unit tests for CLI flags
    - Test argparse: 4 flags mới được parse đúng
    - Test `--auto-capture` + `--screen-dir` → ưu tiên auto-capture
    - Test Playwright ImportError → exit code 1 + hướng dẫn
    - File: `tests/capturer/test_cli.py`
    - _Requirements: 6.1, 6.2, 6.6_

- [x] 11. Final checkpoint — Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks đánh dấu `*` là optional, có thể bỏ qua để MVP nhanh hơn
- Mỗi task tham chiếu requirements cụ thể để traceability
- Property tests dùng Hypothesis, chạy tối đa 100 iterations mỗi property
- Integration tests (`test_e2e_capture.py`) không nằm trong scope tasks này — chỉ chạy khi `PLAYWRIGHT_INTEGRATION=1`
