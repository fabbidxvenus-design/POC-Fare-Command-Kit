# Design Document: auto-capture-screenshot

## Overview

Feature `auto-capture-screenshot` tự động hóa quy trình chụp và annotate màn hình cho tool `v8_md_to_xlsx`. Thay vì dùng ảnh tĩnh, tool sẽ khởi động React/Vite app, đọc design spec MD để xác định sections, dùng Playwright chụp từng section, rồi dùng Pillow annotate ảnh trước khi `image_embedder.py` inject vào XLSX.

### Mục tiêu thiết kế

- **Tái sử dụng**: Dùng lại `parse_md()` và `parse_screen_composition()` hiện có, không duplicate logic
- **Tách biệt**: Module `capturer/` hoàn toàn độc lập, CLI chỉ gọi public API
- **Graceful degradation**: Lỗi ở một section không dừng toàn bộ run
- **Idempotent**: Chạy lại với `--force` overwrite ảnh cũ, không có side effects khác

---

## Architecture

### Component Diagram

```mermaid
graph TD
    CLI[cli.py] -->|--auto-capture| CO[CaptureOrchestrator]
    CO --> SM[ServerManager]
    CO --> BD[BrowserDriver]
    CO --> MSR[MDSectionReader]
    CO --> AN[Annotator]
    SM -->|subprocess| Vite[Vite Dev Server :5173]
    SM -->|subprocess| Mock[Mock Server :3010]
    BD -->|Playwright| Chrome[Headless Chromium]
    MSR -->|reuse| MP[parser/md_parser.py]
    MSR -->|reuse| LP[parser/layout_parser.py]
    AN -->|Pillow| PNG[Annotated PNGs]
    PNG --> IE[injector/image_embedder.py]
    IE --> XLSX[Output .xlsx]
```

### Data Flow

```
MD file
  └─► MDSectionReader.read(md_path)
        └─► List[SectionCapturePlan]  (S0 overview + S1..SN sections)
              └─► CaptureOrchestrator.run()
                    ├─► ServerManager.start()  (nếu chưa chạy)
                    ├─► BrowserDriver.navigate(url)
                    ├─► BrowserDriver.screenshot(path)  × (N+1)
                    ├─► Annotator.annotate_overview(S0, section_bboxes)
                    ├─► Annotator.annotate_section(Sn, items)  × N
                    └─► CaptureResult  →  screen_dir  →  image_embedder
```

---

## Components and Interfaces

### Package Structure

```
claude-kit-export/v8_md_to_xlsx/
└── capturer/
    ├── __init__.py          # public API: capture_screen()
    ├── models.py            # dataclasses: SectionCapturePlan, SectionBBox, CaptureResult
    ├── orchestrator.py      # CaptureOrchestrator — điều phối toàn bộ flow
    ├── server_manager.py    # ServerManager — quản lý Vite + Mock subprocess
    ├── browser_driver.py    # BrowserDriver — Playwright wrapper
    ├── md_section_reader.py # MDSectionReader — đọc sections từ MD
    ├── annotator.py         # Annotator — vẽ bbox và số thứ tự lên ảnh
    └── screen_map.yaml      # ScreenName → URL path mapping
```

### `capturer/__init__.py` — Public API

```python
def capture_screen(
    md_path: Path,
    app_dir: Path,
    out_dir: Path,
    annotate: bool = True,
    force: bool = False,
) -> CaptureResult:
    """Entry point cho CLI và standalone mode."""
```

### `capturer/models.py`

```python
@dataclass
class SectionCapturePlan:
    index: int           # 0 = overview, 1..N = sections
    name: str            # tên section (e.g. "検索条件エリア")
    slug: str            # filename slug (e.g. "s1-kensaku-joken-eria")
    items: List[str]     # danh sách tên items từ ### 1.4
    scroll_selector: str | None  # CSS selector để scroll đến section
    excel_order: int     # thứ tự trong Excel (= index)

@dataclass
class SectionBBox:
    section_name: str
    x: int
    y: int
    width: int
    height: int
    color: str           # hex color từ palette

@dataclass
class CaptureResult:
    screen_name: str
    out_dir: Path
    plans: List[SectionCapturePlan]
    succeeded: List[int]   # indices thành công
    failed: List[int]      # indices thất bại
    
    @property
    def success_count(self) -> int: ...
    @property
    def failure_count(self) -> int: ...
    @property
    def all_failed(self) -> bool: ...
```

### `capturer/server_manager.py`

```python
class ServerManager:
    """Quản lý Vite dev server và Mock server như subprocess."""
    
    def __init__(self, app_dir: Path, vite_port: int = 5173, mock_port: int = 3010): ...
    
    def is_running(self, port: int) -> bool:
        """Gửi HTTP GET đến localhost:{port}, trả về True nếu HTTP 200."""
    
    def start(self) -> None:
        """Khởi động Vite (và Mock nếu cần). Chờ tối đa 30s.
        Raises ServerStartupError nếu timeout."""
    
    def stop(self) -> None:
        """Dừng chỉ các server do ServerManager đã khởi động."""
    
    def __enter__(self) -> "ServerManager": ...
    def __exit__(self, *args) -> None: ...
```

**Quyết định thiết kế**: `ServerManager` track `_started_by_us: bool` để chỉ dừng server mà nó đã khởi động, không ảnh hưởng server do user tự chạy.

### `capturer/browser_driver.py`

```python
class BrowserDriver:
    """Playwright wrapper cho headless Chromium."""
    
    VIEWPORT = {"width": 1440, "height": 900}
    
    def __init__(self): ...
    
    def start(self) -> None:
        """Khởi động Playwright, tạo browser + page với viewport 1440×900."""
    
    def stop(self) -> None:
        """Đóng browser, giải phóng tài nguyên."""
    
    def login(self, base_url: str, username: str = "admin", password: str = "admin") -> None:
        """Navigate đến login page, điền credentials, submit, chờ redirect."""
    
    def navigate(self, url: str) -> None:
        """Navigate đến URL, chờ networkidle (timeout 500ms)."""
    
    def screenshot(self, path: Path, full_page: bool = True) -> None:
        """Chụp screenshot, lưu vào path."""
    
    def scroll_to(self, selector: str) -> bool:
        """Scroll đến element khớp selector. Trả về False nếu không tìm thấy."""
    
    def find_section_bbox(self, selector: str) -> BBox | None:
        """Dùng page.evaluate() để lấy getBoundingClientRect() của element.
        Trả về None nếu element không tồn tại."""
    
    def __enter__(self) -> "BrowserDriver": ...
    def __exit__(self, *args) -> None: ...
```

**Quyết định thiết kế**: `find_section_bbox()` dùng `page.evaluate()` với JS `document.querySelector(selector)?.getBoundingClientRect()` để lấy tọa độ DOM element. Fallback khi không tìm được: chia đều viewport theo số sections.

### `capturer/md_section_reader.py`

```python
class MDSectionReader:
    """Đọc MD file, trích xuất sections và items từ ### 1.4 表示項目."""
    
    def read(self, md_path: Path) -> List[SectionCapturePlan]:
        """Parse MD, tạo danh sách SectionCapturePlan.
        
        Luôn có S0 (overview) là phần tử đầu tiên.
        S1..SN tương ứng với các #### subsections trong ### 1.4.
        """
    
    def _extract_screen_name(self, md_path: Path, doc: Document) -> str:
        """Lấy tên màn hình từ screen_name_physical hoặc tên file."""
    
    def _build_scroll_selector(self, section_name: str) -> str | None:
        """Map tên section → CSS selector dựa trên convention của React app.
        
        Ví dụ: "検索条件" → ".search-panel", "一覧" → ".data-grid"
        """
    
    def _slugify(self, name: str) -> str:
        """Chuyển tên section thành filename slug."""
```

**Quyết định thiết kế**: `MDSectionReader` tái sử dụng `parse_md()` từ `parser/md_parser.py` và `parse_screen_composition()` từ `parser/layout_parser.py`. Không duplicate logic parse.

### `capturer/annotator.py`

```python
PALETTE = ["#E63946", "#2A9D8F", "#E9C46A", "#F4A261", "#457B9D", "#6A4C93"]
CIRCLE_DIAMETER = 24   # px
CIRCLE_COLOR = "#FF0000"
TEXT_COLOR = "#FFFFFF"
FONT_SIZE = 14
BORDER_WIDTH = 2
MAX_ITEMS = 20

class Annotator:
    """Vẽ annotations lên ảnh dùng Pillow."""
    
    def annotate_overview(
        self,
        img_path: Path,
        section_bboxes: List[SectionBBox],
    ) -> None:
        """Vẽ colored bounding boxes + labels lên S0 overview image.
        
        In-place: overwrite img_path.
        """
    
    def annotate_section(
        self,
        img_path: Path,
        items: List[str],
    ) -> None:
        """Vẽ numbered circles (1, 2, 3...) lên S1+ section image.
        
        Tối đa MAX_ITEMS items. In-place: overwrite img_path.
        """
    
    def _draw_circle_number(
        self,
        draw: ImageDraw,
        x: int, y: int,
        number: int,
    ) -> None:
        """Vẽ hình tròn đỏ với số trắng tại (x, y)."""
    
    def _draw_bbox(
        self,
        draw: ImageDraw,
        bbox: SectionBBox,
        label: str,
    ) -> None:
        """Vẽ rectangle + label tại góc trên trái."""
```

**Quyết định thiết kế về vị trí numbered circles**: Vị trí của mỗi circle được tính bằng cách chia đều chiều cao viewport theo số items. Đây là approximation vì không có DOM coordinates cho từng item trong screenshot. Nếu cần chính xác hơn, có thể dùng `find_section_bbox()` cho từng item trước khi chụp.

### `capturer/orchestrator.py`

```python
class CaptureOrchestrator:
    """Điều phối toàn bộ capture flow."""
    
    MAX_RETRIES = 3
    RETRY_DELAY = 2.0  # seconds
    
    def __init__(
        self,
        server_manager: ServerManager,
        browser_driver: BrowserDriver,
        reader: MDSectionReader,
        annotator: Annotator,
        screen_map: dict[str, str],
    ): ...
    
    def run(
        self,
        md_path: Path,
        out_dir: Path,
        annotate: bool = True,
        force: bool = False,
    ) -> CaptureResult:
        """Chạy toàn bộ capture pipeline cho một MD file."""
    
    def _capture_with_retry(
        self,
        plan: SectionCapturePlan,
        out_path: Path,
    ) -> bool:
        """Chụp một section với retry logic. Trả về True nếu thành công."""
    
    def _print_summary(self, result: CaptureResult) -> None:
        """In summary report: tổng số, thành công, thất bại."""
```

### `capturer/screen_map.yaml`

```yaml
DriverMaster: /driver-master
TokuisakiMaster: /tokuisaki-master
KeyboardInvoiceRegistration: /keyboard-invoice
OkurijoHaisyaEdit: /okurijo-haisya
InvoiceTableRegistration: /invoice-table
InvoiceRegistration: /invoice-registration
```

### CLI Changes (`cli.py`)

Thêm các flags sau vào `parse_args()`:

```python
ap.add_argument("--auto-capture", action="store_true",
                help="tự động chụp screenshots thay vì dùng ảnh tĩnh")
ap.add_argument("--app-dir", type=Path,
                default=Path(r"d:\scripts\.POC\frontend"),
                help="thư mục frontend app (Vite)")
ap.add_argument("--capture-only", action="store_true",
                help="chỉ chụp ảnh, không generate XLSX")
ap.add_argument("--no-annotate", action="store_true",
                help="bỏ qua bước annotation")
```

Logic trong `main()`:

```python
if args.auto_capture:
    # Kiểm tra Playwright
    try:
        import playwright
    except ImportError:
        print("ERROR: Playwright chưa được cài.")
        print("  pip install playwright && playwright install chromium")
        return 1
    
    from capturer import capture_screen
    result = capture_screen(
        md_path=args.md_path,
        app_dir=args.app_dir,
        out_dir=auto_out_dir,
        annotate=not args.no_annotate,
    )
    if result.all_failed:
        raise CaptureRunError(...)
    args.screen_dir = result.out_dir  # tiếp tục pipeline XLSX

if args.capture_only:
    return 0
```

---

## Data Models

### `SectionCapturePlan` — kế hoạch chụp cho một section

| Field | Type | Mô tả |
|-------|------|--------|
| `index` | `int` | 0 = S0 overview, 1..N = sections |
| `name` | `str` | Tên section từ MD (e.g. "検索条件エリア") |
| `slug` | `str` | Filename slug (e.g. "s1-kensaku-joken-eria") |
| `items` | `List[str]` | Danh sách tên items từ `### 1.4` |
| `scroll_selector` | `str \| None` | CSS selector để scroll đến section |
| `excel_order` | `int` | Thứ tự trong Excel = index |

### `SectionBBox` — bounding box của một section trên màn hình

| Field | Type | Mô tả |
|-------|------|--------|
| `section_name` | `str` | Tên section |
| `x`, `y` | `int` | Tọa độ góc trên trái (pixels) |
| `width`, `height` | `int` | Kích thước (pixels) |
| `color` | `str` | Hex color từ palette |

### `CaptureResult` — kết quả của một capture run

| Field | Type | Mô tả |
|-------|------|--------|
| `screen_name` | `str` | Tên màn hình |
| `out_dir` | `Path` | Thư mục output |
| `plans` | `List[SectionCapturePlan]` | Tất cả capture plans |
| `succeeded` | `List[int]` | Indices thành công |
| `failed` | `List[int]` | Indices thất bại |

### Section → DOM Selector Mapping

`MDSectionReader._build_scroll_selector()` dùng keyword matching:

| Keyword trong tên section | CSS Selector |
|--------------------------|--------------|
| `検索` | `.search-panel` |
| `一覧` / `グリッド` | `.data-grid` |
| `編集` / `フォーム` | `.edit-form` |
| `入力` | `.input-area` |
| `配車` | `.haisya-panel` |
| (không khớp) | `None` (fallback: viewport hiện tại) |

---

## Correctness Properties


*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Số capture plans = số sections + 1

*For any* MD file hợp lệ chứa N subsections trong `### 1.4 表示項目` (N ≥ 0), `MDSectionReader.read()` SHALL trả về đúng N+1 `SectionCapturePlan` (S0 overview + S1..SN), với `plans[0].index == 0` và `plans[0].name == "overview"`.

**Validates: Requirements 3.2, 3.3, 3.4**

### Property 2: Annotation không thay đổi kích thước ảnh

*For any* ảnh PNG hợp lệ với kích thước (W, H), sau khi gọi `annotate_overview()` hoặc `annotate_section()`, kích thước ảnh output SHALL bằng (W, H) — annotation không resize ảnh.

**Validates: Requirements 5.2, 5.6, 5.9**

### Property 3: Số bbox trong S0 annotation = số sections

*For any* S0 screenshot và danh sách N `SectionBBox`, `annotate_overview()` SHALL vẽ đúng N bounding boxes lên ảnh, mỗi bbox có màu từ palette tương ứng với `PALETTE[i % len(PALETTE)]`.

**Validates: Requirements 5.1, 5.2, 5.4**

### Property 4: Số numbered circles ≤ min(item_count, 20)

*For any* section screenshot và danh sách items với `len(items) = K`, `annotate_section()` SHALL vẽ đúng `min(K, 20)` numbered circles — không bao giờ vượt quá 20.

**Validates: Requirements 5.6, 5.8**

### Property 5: Filename slug hợp lệ

*For any* `SectionCapturePlan` với `index = n` và `name = s`, `slug` SHALL khớp pattern `s{n}-[a-z0-9-]+` (chỉ chứa chữ thường, số, gạch ngang), và filename output SHALL là `S{n}-{slug}.png`.

**Validates: Requirements 3.5**

### Property 6: Screen name resolution nhất quán

*For any* MD file, tên màn hình được extract SHALL là `screen_name_physical` từ metadata nếu field tồn tại, hoặc prefix trước dấu `-` trong tên file nếu không có metadata. Với tên màn hình đã extract, lookup trong `screen_map` SHALL trả về URL path nếu key tồn tại, hoặc `None` nếu không có.

**Validates: Requirements 2.2, 2.3, 2.4**

### Property 7: Server lifecycle — chỉ dừng server do tool khởi động

*For any* capture run, nếu `ServerManager` không khởi động server (server đã chạy sẵn trước khi `start()` được gọi), thì `stop()` SHALL không terminate bất kỳ process nào.

**Validates: Requirements 1.5, 1.6**

### Property 8: Retry không vượt quá 3 lần

*For any* section capture thất bại liên tục, `_capture_with_retry()` SHALL thử tối đa 3 lần và trả về `False` sau lần thứ 3 — không retry vô hạn.

**Validates: Requirements 7.1, 7.2**

---

## Error Handling

### Exception Hierarchy

```python
class CaptureError(Exception): ...
class ServerStartupError(CaptureError): ...   # Req 1.4: timeout khởi động server
class CaptureRunError(CaptureError): ...      # Req 7.4: tất cả sections thất bại
class ScreenNotFoundError(CaptureError): ...  # Req 2.4: screen không có trong map
```

### Error Handling Strategy

| Tình huống | Hành động |
|-----------|-----------|
| Server không start sau 30s | Raise `ServerStartupError`, dừng subprocess |
| Screen không có trong screen_map | Log warning, bỏ qua màn hình (không raise) |
| Screenshot timeout/network error | Retry tối đa 3 lần, delay 2s |
| Tất cả sections của một màn hình thất bại | Raise `CaptureRunError` |
| Browser crash | Đóng browser, giải phóng tài nguyên, re-raise |
| Playwright chưa cài | Print hướng dẫn cài đặt, exit code 1 |
| DOM element không tìm thấy | Log warning, fallback: chia đều viewport |
| Annotation lỗi (Pillow) | Log warning, giữ ảnh gốc không annotate |

### Resource Cleanup

`BrowserDriver` và `ServerManager` đều implement context manager protocol (`__enter__`/`__exit__`) để đảm bảo cleanup ngay cả khi có exception:

```python
with ServerManager(app_dir) as sm:
    with BrowserDriver() as bd:
        # capture logic
        # cleanup tự động khi exit block
```

---

## Testing Strategy

### Dual Testing Approach

Feature này có cả pure functions (MDSectionReader, Annotator) và side-effect operations (ServerManager, BrowserDriver). Chiến lược:

- **Property-based tests** (Hypothesis): cho pure functions — MDSectionReader, Annotator
- **Unit tests** (pytest + mocks): cho ServerManager, BrowserDriver, CaptureOrchestrator
- **Integration tests**: cho end-to-end flow với real Playwright (optional, CI-gated)

### Property-Based Testing (Hypothesis)

Dùng thư viện **Hypothesis** (Python). Mỗi property test chạy tối đa **100 iterations**.

```python
# Tag format: Feature: auto-capture-screenshot, Property {n}: {text}
```

**Property 1** — `test_section_reader_plan_count`:
```python
@given(sections=st.lists(st.text(min_size=1), min_size=0, max_size=10))
# Feature: auto-capture-screenshot, Property 1: N sections → N+1 plans
def test_section_reader_plan_count(sections):
    md = build_mock_md(sections)
    plans = MDSectionReader().read(md)
    assert len(plans) == len(sections) + 1
    assert plans[0].index == 0
```

**Property 2** — `test_annotation_preserves_dimensions`:
```python
@given(width=st.integers(100, 2000), height=st.integers(100, 2000),
       bboxes=st.lists(section_bbox_strategy(), max_size=6))
# Feature: auto-capture-screenshot, Property 2: annotation không resize ảnh
def test_annotation_preserves_dimensions(width, height, bboxes):
    img = create_blank_image(width, height)
    annotator = Annotator()
    annotator.annotate_overview(img, bboxes)
    assert img.size == (width, height)
```

**Property 3** — `test_overview_bbox_count`:
```python
@given(n=st.integers(1, 6))
# Feature: auto-capture-screenshot, Property 3: N bboxes → N rectangles
def test_overview_bbox_count(n):
    bboxes = [make_bbox(i) for i in range(n)]
    result = annotate_and_count_rectangles(bboxes)
    assert result == n
```

**Property 4** — `test_annotate_section_max_items`:
```python
@given(items=st.lists(st.text(min_size=1), min_size=21, max_size=50))
# Feature: auto-capture-screenshot, Property 4: max 20 circles
def test_annotate_section_max_items(items):
    circles = count_circles_after_annotate(items)
    assert circles == 20
```

**Property 5** — `test_filename_slug_valid`:
```python
@given(index=st.integers(0, 20), name=st.text(min_size=1, max_size=50))
# Feature: auto-capture-screenshot, Property 5: slug hợp lệ
def test_filename_slug_valid(index, name):
    plan = build_plan(index, name)
    assert re.match(r'^s\d+-[a-z0-9-]+$', plan.slug)
```

**Property 6** — `test_screen_name_resolution`:
```python
@given(screen_map=st.dictionaries(st.text(min_size=1), st.text(min_size=1)),
       name=st.text(min_size=1))
# Feature: auto-capture-screenshot, Property 6: screen name resolution
def test_screen_name_resolution(screen_map, name):
    result = lookup_screen(screen_map, name)
    if name in screen_map:
        assert result == screen_map[name]
    else:
        assert result is None
```

**Property 7** — `test_server_stop_only_if_started`:
```python
@given(was_running=st.booleans())
# Feature: auto-capture-screenshot, Property 7: server lifecycle
def test_server_stop_only_if_started(was_running):
    sm = ServerManager(mock_app_dir)
    sm._started_by_us = not was_running
    stop_called = track_stop_calls(sm)
    sm.stop()
    assert stop_called == (not was_running)
```

**Property 8** — `test_retry_max_3`:
```python
@given(fail_count=st.integers(1, 10))
# Feature: auto-capture-screenshot, Property 8: retry ≤ 3
def test_retry_max_3(fail_count):
    attempt_count = 0
    def always_fail():
        nonlocal attempt_count
        attempt_count += 1
        raise TimeoutError()
    result = capture_with_retry(always_fail)
    assert attempt_count <= 3
    assert result is False
```

### Unit Tests (pytest)

- `test_server_manager.py`: mock subprocess, verify start/stop/is_running
- `test_browser_driver.py`: mock Playwright, verify navigate/screenshot sequence
- `test_orchestrator.py`: mock tất cả dependencies, verify flow và error handling
- `test_cli.py`: argparse tests, verify flags được parse đúng

### Integration Tests (optional, CI-gated)

- `test_e2e_capture.py`: chạy với real Playwright + real Vite server
- Chỉ chạy khi `PLAYWRIGHT_INTEGRATION=1` env var được set
- Verify end-to-end: MD → screenshots → annotated PNGs

### Test File Structure

```
claude-kit-export/v8_md_to_xlsx/
└── tests/
    ├── capturer/
    │   ├── test_md_section_reader.py   # Properties 1, 5, 6
    │   ├── test_annotator.py           # Properties 2, 3, 4
    │   ├── test_server_manager.py      # Property 7, unit tests
    │   ├── test_browser_driver.py      # Unit tests (mocked)
    │   ├── test_orchestrator.py        # Property 8, unit tests
    │   └── test_e2e_capture.py         # Integration (CI-gated)
    └── conftest.py                     # Shared fixtures
```
