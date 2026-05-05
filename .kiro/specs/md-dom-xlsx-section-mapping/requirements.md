# Requirements Document

## Introduction

Tính năng này thay thế logic hiện tại của `capturer/` trong project `v8_md_to_xlsx` — vốn dùng CSS selector cứng để xác định bbox của từng section trên màn hình. Thay vào đó, hệ thống sẽ:

1. Đọc section names từ file Markdown thiết kế màn hình (MD)
2. Scan các visual block trong vùng content của DOM (bỏ qua sidebar, header)
3. Cross-match section name từ MD với text content của DOM block bằng fuzzy matching
4. Trả về bbox chính xác từ DOM, được xác nhận bởi MD

Kết quả bbox được dùng để crop screenshot đúng vùng và embed vào đúng section trong sheet `画面レイアウト` của XLSX output.

---

## Glossary

- **MD_Reader**: Module đọc file Markdown và trích xuất danh sách section names.
- **DOM_Scanner**: Module scan DOM trong vùng content, trả về danh sách visual blocks kèm text và bbox.
- **Section_Matcher**: Module thực hiện fuzzy cross-match giữa section names (từ MD) và DOM blocks (từ DOM_Scanner).
- **SectionBBox**: Data model chứa thông tin bbox (x, y, width, height) của một section, kèm section name và confidence score.
- **Visual_Block**: Một DOM element trong vùng content có text content và bounding box xác định được.
- **Content_Area**: Vùng DOM tương ứng với `MAIN.ant-layout-content` — bỏ qua sidebar, header, footer.
- **Fuzzy_Score**: Điểm tương đồng (0.0–1.0) giữa section name và text content của một DOM block.
- **Confidence_Threshold**: Ngưỡng Fuzzy_Score tối thiểu để chấp nhận một match (mặc định: 0.6).
- **CSS_Fallback**: Logic cũ dùng CSS selector cứng để tìm bbox khi fuzzy match thất bại.
- **Capture_Plan**: Danh sách các SectionBBox cho một màn hình, được dùng bởi orchestrator để crop và embed ảnh.

---

## Requirements

### Requirement 1: Trích xuất section names từ MD

**User Story:** As a developer, I want to extract section names from a Markdown screen design file, so that I can use them as keys for DOM cross-matching.

#### Acceptance Criteria

1. WHEN a Markdown file is provided, THE MD_Reader SHALL extract all section names defined by heading markers (`#`, `##`, `###`).
2. THE MD_Reader SHALL preserve the original text of each section name, including Japanese characters and special characters.
3. WHEN a Markdown file contains no headings, THE MD_Reader SHALL return an empty list without raising an error.
4. IF a Markdown file path does not exist or is unreadable, THEN THE MD_Reader SHALL raise a descriptive `MDReadError` exception.
5. THE MD_Reader SHALL return section names in the order they appear in the file (top-to-bottom).

---

### Requirement 2: Scan visual blocks từ DOM content area

**User Story:** As a developer, I want to scan DOM elements within the content area and extract their text and bounding boxes, so that I can match them against MD section names.

#### Acceptance Criteria

1. WHEN a page is loaded in the browser, THE DOM_Scanner SHALL scan only elements within `MAIN.ant-layout-content`, excluding sidebar, header, and footer elements.
2. THE DOM_Scanner SHALL return a list of Visual_Blocks, each containing: element reference, text content (innerText), and bounding box (x, y, width, height) in viewport coordinates.
3. THE DOM_Scanner SHALL exclude Visual_Blocks with empty or whitespace-only text content.
4. THE DOM_Scanner SHALL exclude Visual_Blocks with zero-area bounding boxes (width = 0 or height = 0).
5. WHEN multiple nested elements exist, THE DOM_Scanner SHALL include both parent and child elements as separate Visual_Blocks to maximize match opportunities.
6. IF `MAIN.ant-layout-content` is not found in the DOM, THEN THE DOM_Scanner SHALL raise a descriptive `ContentAreaNotFoundError` exception.

---

### Requirement 3: Fuzzy cross-match section name ↔ DOM block

**User Story:** As a developer, I want to fuzzy-match each MD section name against DOM block text content, so that I can find the correct DOM element even when text is not identical.

#### Acceptance Criteria

1. WHEN a section name and a list of Visual_Blocks are provided, THE Section_Matcher SHALL compute a Fuzzy_Score between the section name and the text content of each Visual_Block.
2. THE Section_Matcher SHALL use token-based fuzzy matching (e.g., `rapidfuzz.fuzz.partial_ratio` hoặc `difflib.SequenceMatcher`) để xử lý trường hợp section name là substring của DOM text.
3. WHEN multiple Visual_Blocks have the same highest Fuzzy_Score, THE Section_Matcher SHALL select the Visual_Block with the largest area (width × height).
4. WHEN the best Fuzzy_Score is below the Confidence_Threshold (0.6), THE Section_Matcher SHALL return `None` for that section name (no match).
5. THE Section_Matcher SHALL return a `SectionBBox` containing: section name, matched bbox, and Fuzzy_Score for each successfully matched section.
6. THE Section_Matcher SHALL process all section names independently — a failed match for one section SHALL NOT affect matching of other sections.

---

### Requirement 4: Fallback về CSS selector khi fuzzy match thất bại

**User Story:** As a developer, I want the system to fall back to the existing CSS selector logic when fuzzy matching fails, so that capture does not break for unmatched sections.

#### Acceptance Criteria

1. WHEN `Section_Matcher` returns `None` for a section name, THE CSS_Fallback SHALL attempt to find the section bbox using the existing hardcoded CSS selector mapping.
2. THE CSS_Fallback SHALL log a warning message indicating which section name triggered the fallback and the CSS selector used.
3. IF both fuzzy match and CSS_Fallback fail for a section, THEN THE CSS_Fallback SHALL return `None` for that section and log an error.
4. THE CSS_Fallback SHALL NOT raise an exception when a section cannot be matched — it SHALL return `None` and allow the orchestrator to handle the missing bbox.

---

### Requirement 5: Tích hợp vào Capture_Plan

**User Story:** As a developer, I want the new matching logic to produce a Capture_Plan compatible with the existing orchestrator, so that the rest of the pipeline (screenshot crop, XLSX embed) works without changes.

#### Acceptance Criteria

1. WHEN matching is complete for all sections of a screen, THE Section_Matcher SHALL return a `Capture_Plan` — a list of `SectionBBox` objects in the same order as the MD section names.
2. THE `SectionBBox` model SHALL be backward-compatible with the existing `SectionBBox` used by `orchestrator.py` and `image_embedder.py`.
3. WHEN a section has no bbox (both fuzzy and fallback failed), THE Section_Matcher SHALL include a `SectionBBox` with `bbox=None` in the Capture_Plan so the orchestrator can skip it gracefully.
4. THE Section_Matcher SHALL expose a single public function `build_capture_plan(md_path, page)` that encapsulates the full MD → DOM → match pipeline.

---

### Requirement 6: Logging và observability

**User Story:** As a developer, I want detailed logs of the matching process, so that I can debug mismatches and tune the fuzzy threshold.

#### Acceptance Criteria

1. THE Section_Matcher SHALL log each match attempt with: section name, best-matched DOM text, Fuzzy_Score, and match result (matched / fallback / failed).
2. WHEN a match is accepted, THE Section_Matcher SHALL log the bbox coordinates and Fuzzy_Score at DEBUG level.
3. WHEN a fallback is triggered, THE Section_Matcher SHALL log a WARNING with the section name and reason.
4. WHEN a section fails both fuzzy and fallback, THE Section_Matcher SHALL log an ERROR with the section name.
5. THE Section_Matcher SHALL NOT log any personally identifiable information — log entries SHALL contain only section names, scores, and bbox coordinates.
