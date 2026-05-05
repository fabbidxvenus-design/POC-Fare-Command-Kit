# Design Document: md-dom-xlsx-section-mapping

## Overview

Tính năng này thay thế logic CSS-selector cứng trong `capturer/section_matcher.py` bằng một pipeline 3 bước:

1. **MD_Reader** — đọc file Markdown thiết kế màn hình, trích xuất danh sách section names từ heading markers.
2. **DOM_Scanner** — scan DOM trong vùng `MAIN.ant-layout-content` qua Playwright, trả về danh sách `Visual_Block` kèm text và bbox.
3. **Section_Matcher** — fuzzy cross-match section names (từ MD) với DOM blocks, với fallback về CSS selector khi cần.

Output là một `Capture_Plan` (list of `SectionBBox`) tương thích ngược với `orchestrator.py` và `image_embedder.py` hiện tại.

---

## Architecture

```mermaid
flowchart TD
    A[MD file path] --> B[MD_Reader\nread_section_names]
    C[Playwright Page] --> D[DOM_Scanner\nscan_visual_blocks]
    B --> E[Section_Matcher\nbuild_capture_plan]
    D --> E
    E --> F{Fuzzy score\n>= threshold?}
    F -- Yes --> G[SectionBBox\nwith bbox + score]
    F -- No --> H[CSS_Fallback\nlookup selector]
    H --> I{CSS match\nfound?}
    I -- Yes --> J[SectionBBox\nfrom CSS bbox]
    I -- No --> K[SectionBBox\nbbox=None]
    G --> L[Capture_Plan]
    J --> L
    K --> L
    L --> M[orchestrator.py\ncrop + embed]
```

Các module mới nằm trong `capturer/`:

```
capturer/
  md_reader.py          # MD_Reader (mới — tách từ md_section_reader.py)
  dom_scanner.py        # DOM_Scanner (mới)
  section_matcher.py    # Section_Matcher (refactor toàn bộ)
  css_fallback.py       # CSS_Fallback (tách từ logic cũ)
  exceptions.py         # thêm MDReadError, ContentAreaNotFoundError
  models.py             # thêm VisualBlock, cập nhật SectionBBox
```

---

## Components and Interfaces

### MD_Reader (`capturer/md_reader.py`)

```python
def read_section_names(md_path: Path) -> list[str]:
    """Đọc file MD, trả về list section names theo thứ tự xuất hiện.
    
    Raises:
        MDReadError: nếu file không tồn tại hoặc không đọc được.
    """
```

- Nhận `Path`, đọc file với encoding `utf-8-sig`.
- Extract tất cả heading lines (`^#{1,6}\s+(.+)`), lấy phần text sau `#`.
- Preserve nguyên văn text (bao gồm ký tự Nhật, ký tự đặc biệt).
- Trả về `[]` nếu không có heading nào.
- Raise `MDReadError` (subclass `CaptureError`) nếu file không tồn tại.

### DOM_Scanner (`capturer/dom_scanner.py`)

```python
def scan_visual_blocks(page: Page) -> list[VisualBlock]:
    """Scan DOM trong MAIN.ant-layout-content, trả về Visual_Blocks.
    
    Raises:
        ContentAreaNotFoundError: nếu MAIN.ant-layout-content không tìm thấy.
    """
```

- Dùng Playwright `page.evaluate()` để chạy JS trong browser context.
- Scope: `document.querySelector('MAIN.ant-layout-content')`.
- Traverse tất cả descendant elements (bao gồm nested), dùng `TreeWalker` hoặc `querySelectorAll('*')`.
- Với mỗi element: lấy `innerText` và `getBoundingClientRect()`.
- Filter out: text rỗng/whitespace-only, bbox có `width=0` hoặc `height=0`.
- Trả về list `VisualBlock` (element ref không serialize được → lưu `xpath` hoặc `index`).

### Section_Matcher (`capturer/section_matcher.py`)

```python
def build_capture_plan(md_path: Path, page: Page) -> list[SectionBBox]:
    """Pipeline chính: MD → DOM → match → Capture_Plan."""
```

Internally:
1. Gọi `read_section_names(md_path)` → `section_names: list[str]`
2. Gọi `scan_visual_blocks(page)` → `blocks: list[VisualBlock]`
3. Với mỗi `section_name`:
   - Tính `fuzzy_score` với mỗi block (dùng `rapidfuzz.fuzz.partial_ratio`)
   - Nếu `best_score >= CONFIDENCE_THRESHOLD (0.6)`: tạo `SectionBBox` từ best block
   - Nếu tie (same score): chọn block có area lớn nhất
   - Nếu `best_score < 0.6`: gọi `CSS_Fallback`
4. Trả về list `SectionBBox` theo thứ tự `section_names`

### CSS_Fallback (`capturer/css_fallback.py`)

```python
def fallback_bbox(section_name: str, page: Page) -> dict[str, int] | None:
    """Tìm bbox qua CSS selector mapping cũ. Trả về None nếu không tìm thấy."""
```

- Dùng `_SELECTOR_MAP` từ `md_section_reader.py` (keyword → CSS selector).
- Gọi `page.locator(selector).bounding_box()` nếu tìm thấy selector.
- Log WARNING khi triggered, log ERROR khi cả hai đều fail.
- Không raise exception — luôn trả về `None` hoặc bbox dict.

---

## Data Models

### VisualBlock (mới)

```python
@dataclass
class VisualBlock:
    text: str                    # innerText của element
    x: float
    y: float
    width: float
    height: float
    xpath: str | None = None     # để debug/reference

    @property
    def area(self) -> float:
        return self.width * self.height
```

### SectionBBox (cập nhật — backward-compatible)

```python
@dataclass
class SectionBBox:
    section_name: str
    x: int
    y: int
    width: int
    height: int
    color: str                   # hex color từ palette (giữ nguyên)
    # Thêm mới (optional fields để không break existing code):
    fuzzy_score: float | None = None   # None nếu matched qua CSS fallback
    match_method: str = "css"          # "fuzzy" | "css_fallback" | "none"
    bbox: dict[str, int] | None = None # None nếu không match được
```

> Lưu ý: `bbox=None` được dùng khi cả fuzzy và CSS fallback đều thất bại. `orchestrator.py` đã có logic `if not section.bbox: continue` nên backward-compatible.

### MDReadError / ContentAreaNotFoundError (thêm vào `exceptions.py`)

```python
class MDReadError(CaptureError):
    """Raised khi không đọc được file MD."""

class ContentAreaNotFoundError(CaptureError):
    """Raised khi MAIN.ant-layout-content không tìm thấy trong DOM."""
```

---

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Heading extraction preserves order and content

*For any* Markdown string containing N heading lines (with any heading level `#`–`###`), `read_section_names` SHALL return exactly those N heading texts in the same top-to-bottom order, with text preserved verbatim (including Unicode/Japanese characters).

**Validates: Requirements 1.1, 1.2, 1.5**

### Property 2: Visual_Block filtering invariant

*For any* list of DOM elements (including elements with empty text, whitespace-only text, or zero-area bboxes), `scan_visual_blocks` SHALL return only elements where `text.strip() != ""` AND `width > 0` AND `height > 0`.

**Validates: Requirements 2.3, 2.4**

### Property 3: Fuzzy score range

*For any* section name and non-empty list of `VisualBlock`s, the fuzzy score computed for each block SHALL be in the range `[0.0, 100.0]` (as returned by `rapidfuzz.fuzz.partial_ratio`).

**Validates: Requirements 3.1**

### Property 4: Substring match produces high score

*For any* section name `s` that is a non-empty substring of a `VisualBlock`'s text, the fuzzy score between `s` and that block's text SHALL be `>= 60` (the confidence threshold), ensuring the block is matched.

**Validates: Requirements 3.2**

### Property 5: Tie-breaking selects largest area

*For any* set of `VisualBlock`s that all share the same maximum fuzzy score against a section name, `Section_Matcher` SHALL select the block with the largest `width × height` area.

**Validates: Requirements 3.3**

### Property 6: Below-threshold returns None

*For any* section name and list of `VisualBlock`s where the maximum fuzzy score is strictly below `0.6 × 100 = 60`, `Section_Matcher` SHALL return `None` for that section (triggering fallback).

**Validates: Requirements 3.4**

### Property 7: Independent section matching

*For any* list of section names where some names have no good DOM match, the sections that DO have a good match SHALL still return valid `SectionBBox` objects — a failed match for one section SHALL NOT affect others.

**Validates: Requirements 3.6**

### Property 8: CSS_Fallback never raises

*For any* section name (including empty string, Japanese text, or names not in the selector map), `fallback_bbox` SHALL never raise an exception — it SHALL always return either a bbox dict or `None`.

**Validates: Requirements 4.4**

### Property 9: Capture_Plan preserves section order

*For any* list of section names extracted from an MD file, the resulting `Capture_Plan` (list of `SectionBBox`) SHALL contain exactly one entry per section name, in the same order as the input list.

**Validates: Requirements 5.1**

---

## Error Handling

| Situation | Module | Behavior |
|---|---|---|
| MD file không tồn tại | MD_Reader | Raise `MDReadError` với path |
| MD file không có heading | MD_Reader | Return `[]` |
| `MAIN.ant-layout-content` không tìm thấy | DOM_Scanner | Raise `ContentAreaNotFoundError` |
| Fuzzy score < threshold | Section_Matcher | Trigger CSS_Fallback, log WARNING |
| CSS selector không match | CSS_Fallback | Return `None`, log ERROR |
| Cả hai đều fail | Section_Matcher | `SectionBBox(bbox=None)`, log ERROR |
| Playwright không available | DOM_Scanner | Propagate exception (caller xử lý) |

---

## Testing Strategy

### Thư viện

- **Unit/Property tests**: `pytest` + `hypothesis` (đã có trong `requirements-dev.txt`)
- **Fuzzy matching**: `rapidfuzz` (thêm vào `requirements.txt`)
- **Integration tests**: `pytest` + `playwright` (đã có)

### Unit Tests (`tests/capturer/`)

Tập trung vào các ví dụ cụ thể và edge cases:

- `test_md_reader.py`: file không tồn tại → `MDReadError`; file không có heading → `[]`; file với mixed heading levels
- `test_dom_scanner.py`: mock Playwright page với HTML fixture; verify filtering logic
- `test_section_matcher.py`: exact match, partial match, no match, tie-breaking
- `test_css_fallback.py`: known keywords → correct selector; unknown keyword → `None`

### Property Tests (`tests/capturer/test_properties.py`)

Dùng `hypothesis`, mỗi test chạy tối thiểu 100 iterations:

```python
# Feature: md-dom-xlsx-section-mapping, Property 1: Heading extraction preserves order and content
@given(headings=st.lists(st.text(min_size=1), min_size=0, max_size=20))
@settings(max_examples=100)
def test_heading_extraction_preserves_order(headings, tmp_path): ...

# Feature: md-dom-xlsx-section-mapping, Property 2: Visual_Block filtering invariant
@given(blocks=st.lists(visual_block_strategy(), min_size=0, max_size=50))
@settings(max_examples=100)
def test_visual_block_filtering(blocks): ...

# Feature: md-dom-xlsx-section-mapping, Property 4: Substring match produces high score
@given(section_name=st.text(min_size=1, max_size=30), suffix=st.text(min_size=0, max_size=20))
@settings(max_examples=100)
def test_substring_match_high_score(section_name, suffix): ...

# Feature: md-dom-xlsx-section-mapping, Property 6: Below-threshold returns None
@given(section_name=st.text(min_size=1), blocks=st.lists(unrelated_block_strategy(), min_size=1))
@settings(max_examples=100)
def test_below_threshold_returns_none(section_name, blocks): ...

# Feature: md-dom-xlsx-section-mapping, Property 7: Independent section matching
@given(names=st.lists(st.text(min_size=1), min_size=2, max_size=10))
@settings(max_examples=100)
def test_independent_section_matching(names): ...

# Feature: md-dom-xlsx-section-mapping, Property 8: CSS_Fallback never raises
@given(section_name=st.text())
@settings(max_examples=100)
def test_css_fallback_never_raises(section_name): ...

# Feature: md-dom-xlsx-section-mapping, Property 9: Capture_Plan preserves section order
@given(names=st.lists(st.text(min_size=1), min_size=1, max_size=15))
@settings(max_examples=100)
def test_capture_plan_preserves_order(names): ...
```

### Integration Tests

- `tests/capturer/test_dom_scanner_integration.py`: dùng Playwright với HTML fixture file chứa `MAIN.ant-layout-content`, sidebar, header — verify chỉ content area được scan.
- `tests/capturer/test_build_capture_plan_integration.py`: end-to-end với MD file thực + mock Playwright page.
