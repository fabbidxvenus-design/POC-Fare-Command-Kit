# Implementation Plan: md-dom-xlsx-section-mapping

## Overview

Refactor `capturer/` để thay thế CSS selector cứng bằng pipeline MD_Reader → DOM_Scanner → Section_Matcher với fuzzy matching và CSS fallback.

## Tasks

- [x] 1. Cập nhật data models và exceptions
  - Thêm `VisualBlock` dataclass vào `capturer/models.py`
  - Cập nhật `SectionBBox` với các optional fields: `fuzzy_score`, `match_method`, `bbox`
  - Thêm `MDReadError` và `ContentAreaNotFoundError` vào `capturer/exceptions.py`
  - _Requirements: 1.4, 2.6, 5.2_

- [x] 2. Implement MD_Reader
  - [x] 2.1 Tạo `capturer/md_reader.py` với hàm `read_section_names(md_path: Path) -> list[str]`
    - Đọc file với encoding `utf-8-sig`
    - Extract heading lines bằng regex `^#{1,6}\s+(.+)`
    - Raise `MDReadError` nếu file không tồn tại
    - Return `[]` nếu không có heading
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5_

  - [x] 2.2 Write property test cho MD_Reader — Property 1: Heading extraction preserves order and content
    - **Property 1: Heading extraction preserves order and content**
    - **Validates: Requirements 1.1, 1.2, 1.5**

  - [x] 2.3 Write unit tests cho MD_Reader
    - Test file không tồn tại → `MDReadError`
    - Test file không có heading → `[]`
    - Test mixed heading levels, ký tự Nhật
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5_

- [x] 3. Implement DOM_Scanner
  - [x] 3.1 Tạo `capturer/dom_scanner.py` với hàm `scan_visual_blocks(page: Page) -> list[VisualBlock]`
    - Dùng `page.evaluate()` để chạy JS với `TreeWalker` hoặc `querySelectorAll('*')`
    - Scope: `document.querySelector('MAIN.ant-layout-content')`
    - Filter out text rỗng/whitespace-only và bbox có width=0 hoặc height=0
    - Raise `ContentAreaNotFoundError` nếu content area không tìm thấy
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6_

  - [x] 3.2 Write property test cho DOM_Scanner — Property 2: Visual_Block filtering invariant
    - **Property 2: Visual_Block filtering invariant**
    - **Validates: Requirements 2.3, 2.4**

  - [x] 3.3 Write unit tests cho DOM_Scanner
    - Mock Playwright page với HTML fixture
    - Verify filtering logic (empty text, zero-area)
    - Verify `ContentAreaNotFoundError` khi không tìm thấy content area
    - _Requirements: 2.1, 2.3, 2.4, 2.6_

- [x] 4. Checkpoint — Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 5. Implement CSS_Fallback
  - [x] 5.1 Tạo `capturer/css_fallback.py` với hàm `fallback_bbox(section_name: str, page: Page) -> dict[str, int] | None`
    - Migrate `_SELECTOR_MAP` từ `md_section_reader.py`
    - Gọi `page.locator(selector).bounding_box()` nếu tìm thấy selector
    - Log WARNING khi triggered, log ERROR khi cả hai đều fail
    - Không raise exception — luôn return `None` hoặc bbox dict
    - _Requirements: 4.1, 4.2, 4.3, 4.4_

  - [x] 5.2 Write property test cho CSS_Fallback — Property 8: CSS_Fallback never raises
    - **Property 8: CSS_Fallback never raises**
    - **Validates: Requirements 4.4**

  - [x] 5.3 Write unit tests cho CSS_Fallback
    - Test known keywords → correct selector
    - Test unknown keyword → `None`
    - _Requirements: 4.1, 4.3, 4.4_

- [x] 6. Implement Section_Matcher
  - [x] 6.1 Refactor `capturer/section_matcher.py` với hàm `build_capture_plan(md_path: Path, page: Page) -> list[SectionBBox]`
    - Gọi `read_section_names` và `scan_visual_blocks`
    - Tính fuzzy score bằng `rapidfuzz.fuzz.partial_ratio` cho mỗi block
    - Chọn best match nếu score >= 60, tie-break bằng area lớn nhất
    - Gọi `CSS_Fallback` khi score < 60
    - Log theo Requirement 6 (DEBUG/WARNING/ERROR)
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 5.1, 5.3, 5.4, 6.1, 6.2, 6.3, 6.4, 6.5_

  - [x] 6.2 Write property test — Property 3: Fuzzy score range
    - **Property 3: Fuzzy score range**
    - **Validates: Requirements 3.1**

  - [x] 6.3 Write property test — Property 4: Substring match produces high score
    - **Property 4: Substring match produces high score**
    - **Validates: Requirements 3.2**

  - [x] 6.4 Write property test — Property 5: Tie-breaking selects largest area
    - **Property 5: Tie-breaking selects largest area**
    - **Validates: Requirements 3.3**

  - [x] 6.5 Write property test — Property 6: Below-threshold returns None
    - **Property 6: Below-threshold returns None**
    - **Validates: Requirements 3.4**

  - [x] 6.6 Write property test — Property 7: Independent section matching
    - **Property 7: Independent section matching**
    - **Validates: Requirements 3.6**

  - [x] 6.7 Write property test — Property 9: Capture_Plan preserves section order
    - **Property 9: Capture_Plan preserves section order**
    - **Validates: Requirements 5.1**

  - [x] 6.8 Write unit tests cho Section_Matcher
    - Test exact match, partial match, no match, tie-breaking
    - Test `SectionBBox(bbox=None)` khi cả hai đều fail
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6_

- [x] 7. Checkpoint — Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 8. Integration và wiring
  - [x] 8.1 Thêm `rapidfuzz` vào `requirements.txt`
    - _Requirements: 3.2_

  - [x] 8.2 Viết integration test `tests/capturer/test_dom_scanner_integration.py`
    - Dùng Playwright với HTML fixture chứa `MAIN.ant-layout-content`, sidebar, header
    - Verify chỉ content area được scan
    - _Requirements: 2.1, 2.5_

  - [x] 8.3 Viết integration test `tests/capturer/test_build_capture_plan_integration.py`
    - End-to-end với MD file thực + mock Playwright page
    - _Requirements: 5.1, 5.2, 5.3, 5.4_

- [x] 9. Final checkpoint — Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks đánh dấu `*` là optional, có thể bỏ qua để MVP nhanh hơn
- Property tests dùng `hypothesis` với `max_examples=100`
- `rapidfuzz.fuzz.partial_ratio` trả về score trong range `[0, 100]` — threshold là `60`
- `SectionBBox` backward-compatible: `orchestrator.py` đã có `if not section.bbox: continue`
