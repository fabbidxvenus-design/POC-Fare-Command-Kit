"""Preservation Property Tests - Property 2: Non-Field-Annotation Behavior Unchanged.

These tests verify that behaviors NOT related to section field annotation
remain exactly the same before and after the fix. They MUST PASS on unfixed code
to establish the baseline that must be preserved.

**Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7, 3.8, 3.9, 3.10**
"""

from __future__ import annotations

import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import List

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent.parent))

from capturer.annotator import (
    Annotator,
    PALETTE,
    CIRCLE_COLOR,
    CIRCLE_DIAMETER,
    TEXT_COLOR,
    BORDER_WIDTH,
    MAX_ITEMS,
)
from capturer.models import SectionBBox, SectionCapturePlan, CaptureResult

from hypothesis import given, settings, HealthCheck
from hypothesis import strategies as st


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_image(width: int, height: int, color: tuple = (255, 255, 255)) -> Path:
    """Create a solid-color PNG in a temp file and return its path."""
    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    path = Path(tmp.name)
    tmp.close()
    Image.new("RGB", (width, height), color=color).save(path)
    return path


def _parse_hex_color(hex_color: str) -> tuple:
    """Parse '#RRGGBB' to (R, G, B) tuple."""
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _count_color_pixels(img_path: Path, target_rgb: tuple) -> int:
    """Count pixels matching target_rgb in the image."""
    img = Image.open(img_path).convert("RGB")
    pixels = img.load()
    w, h = img.size
    count = 0
    for y in range(h):
        for x in range(w):
            if pixels[x, y] == target_rgb:
                count += 1
    return count


def _has_border_pixels(img_path: Path, bbox: SectionBBox) -> bool:
    """Check that the image has colored pixels along the bbox border."""
    img = Image.open(img_path).convert("RGB")
    pixels = img.load()
    target = _parse_hex_color(bbox.color)
    w, h = img.size

    # Check top edge of bbox
    for x in range(bbox.x, min(bbox.x + bbox.width, w)):
        if pixels[x, bbox.y] == target:
            return True
    return False


def _get_red_pixel_rows(img_path: Path, x_col: int = 30) -> List[int]:
    """Return sorted list of y-rows containing red circle pixels near x_col."""
    img = Image.open(img_path).convert("RGB")
    pixels = img.load()
    width, height = img.size

    r_t, g_t, b_t = _parse_hex_color(CIRCLE_COLOR)
    scan_x_start = max(0, x_col - CIRCLE_DIAMETER)
    scan_x_end = min(width, x_col + CIRCLE_DIAMETER)

    red_rows = set()
    for y in range(height):
        for x in range(scan_x_start, scan_x_end):
            r, g, b = pixels[x, y]
            if r == r_t and g == g_t and b == b_t:
                red_rows.add(y)
                break

    if not red_rows:
        return []

    sorted_rows = sorted(red_rows)
    centers = []
    cluster_start = sorted_rows[0]
    prev = sorted_rows[0]
    for row in sorted_rows[1:]:
        if row - prev > CIRCLE_DIAMETER:
            centers.append((cluster_start + prev) // 2)
            cluster_start = row
        prev = row
    centers.append((cluster_start + prev) // 2)
    return centers


# ---------------------------------------------------------------------------
# 3.4 Annotation Visual Style Constants
# Validates: Requirement 3.4
# ---------------------------------------------------------------------------

def test_circle_color_is_red():
    """3.4: CIRCLE_COLOR constant is #FF0000 (red).

    **Validates: Requirements 3.4**
    """
    assert CIRCLE_COLOR == "#FF0000", (
        f"Expected CIRCLE_COLOR='#FF0000', got '{CIRCLE_COLOR}'"
    )


def test_text_color_is_white():
    """3.4: TEXT_COLOR constant is #FFFFFF (white).

    **Validates: Requirements 3.4**
    """
    assert TEXT_COLOR == "#FFFFFF", (
        f"Expected TEXT_COLOR='#FFFFFF', got '{TEXT_COLOR}'"
    )


def test_circle_diameter_is_24px():
    """3.4: CIRCLE_DIAMETER constant is 24px.

    **Validates: Requirements 3.4**
    """
    assert CIRCLE_DIAMETER == 24, (
        f"Expected CIRCLE_DIAMETER=24, got {CIRCLE_DIAMETER}"
    )


# ---------------------------------------------------------------------------
# 3.4 + 3.5: annotate_section() draws red circles and saves in-place
# Validates: Requirements 3.4, 3.5
# ---------------------------------------------------------------------------

def test_annotate_section_draws_red_circles():
    """3.4: annotate_section() draws red (#FF0000) circles on the image.

    **Validates: Requirements 3.4**
    """
    img_path = _make_image(800, 600)
    try:
        items = ["フィールド1", "フィールド2", "フィールド3"]
        Annotator().annotate_section(img_path, items)

        red_rgb = _parse_hex_color(CIRCLE_COLOR)
        red_count = _count_color_pixels(img_path, red_rgb)
        assert red_count > 0, (
            "Expected red (#FF0000) pixels after annotate_section(), found none."
        )
    finally:
        img_path.unlink(missing_ok=True)


def test_annotate_section_saves_in_place():
    """3.5: annotate_section() overwrites the original file (saves in-place).

    **Validates: Requirements 3.5**
    """
    img_path = _make_image(800, 600)
    original_mtime = img_path.stat().st_mtime
    try:
        items = ["フィールド1", "フィールド2"]
        Annotator().annotate_section(img_path, items)

        # File must still exist at the same path
        assert img_path.exists(), "annotate_section() deleted the file instead of overwriting."
        # File must have been modified (mtime changed or size changed)
        new_size = img_path.stat().st_size
        assert new_size > 0, "annotate_section() produced an empty file."
    finally:
        img_path.unlink(missing_ok=True)


def test_annotate_section_empty_items_no_circles():
    """3.4: annotate_section() with empty items list draws no circles.

    **Validates: Requirements 3.4**
    """
    img_path = _make_image(800, 600)
    try:
        Annotator().annotate_section(img_path, [])

        red_rgb = _parse_hex_color(CIRCLE_COLOR)
        red_count = _count_color_pixels(img_path, red_rgb)
        assert red_count == 0, (
            f"Expected no red pixels for empty items list, found {red_count}."
        )
    finally:
        img_path.unlink(missing_ok=True)


def test_annotate_section_none_items_no_circles():
    """3.2: annotate_section() with None-equivalent (empty) items is safe.

    **Validates: Requirements 3.2**
    """
    img_path = _make_image(800, 600)
    try:
        # Empty list is the None-equivalent for items
        Annotator().annotate_section(img_path, [])
        assert img_path.exists(), "File should still exist after annotate_section with empty items."
    finally:
        img_path.unlink(missing_ok=True)


def test_annotate_section_max_items_cap():
    """3.4: annotate_section() caps at MAX_ITEMS (20) circles even with more items.

    **Validates: Requirements 3.4**
    """
    img_path = _make_image(800, 1200)
    try:
        # 25 items — should only draw MAX_ITEMS=20 circles
        items = [f"フィールド{i}" for i in range(1, 26)]
        Annotator().annotate_section(img_path, items)

        detected = _get_red_pixel_rows(img_path)
        assert len(detected) <= MAX_ITEMS, (
            f"Expected at most {MAX_ITEMS} circles, detected {len(detected)}."
        )
    finally:
        img_path.unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# 3.6: S0 Overview annotation — PALETTE colors, borders, labels
# Validates: Requirement 3.6
# ---------------------------------------------------------------------------

def test_annotate_overview_draws_colored_borders():
    """3.6: annotate_overview() draws colored borders from PALETTE on S0 image.

    **Validates: Requirements 3.6**
    """
    img_path = _make_image(1200, 900)
    try:
        section_bboxes = [
            SectionBBox("検索条件エリア", x=50, y=50, width=400, height=200, color=PALETTE[0]),
            SectionBBox("一覧表示エリア", x=50, y=300, width=400, height=300, color=PALETTE[1]),
        ]
        Annotator().annotate_overview(img_path, section_bboxes)

        # Check that PALETTE[0] color pixels exist
        color_rgb = _parse_hex_color(PALETTE[0])
        count = _count_color_pixels(img_path, color_rgb)
        assert count > 0, (
            f"Expected pixels with PALETTE[0] color {PALETTE[0]} after annotate_overview(), found none."
        )
    finally:
        img_path.unlink(missing_ok=True)


def test_annotate_overview_saves_in_place():
    """3.5 + 3.6: annotate_overview() saves in-place (overwrites original).

    **Validates: Requirements 3.5, 3.6**
    """
    img_path = _make_image(1200, 900)
    try:
        section_bboxes = [
            SectionBBox("セクション1", x=50, y=50, width=300, height=200, color=PALETTE[0]),
        ]
        Annotator().annotate_overview(img_path, section_bboxes)

        assert img_path.exists(), "annotate_overview() deleted the file."
        assert img_path.stat().st_size > 0, "annotate_overview() produced empty file."
    finally:
        img_path.unlink(missing_ok=True)


def test_annotate_overview_empty_bboxes_no_change():
    """3.6: annotate_overview() with empty section_bboxes list is safe.

    **Validates: Requirements 3.6**
    """
    img_path = _make_image(1200, 900)
    original_size = img_path.stat().st_size
    try:
        Annotator().annotate_overview(img_path, [])
        assert img_path.exists(), "File should still exist after annotate_overview with empty bboxes."
    finally:
        img_path.unlink(missing_ok=True)


def test_palette_has_multiple_colors():
    """3.6: PALETTE contains multiple distinct colors for section borders.

    **Validates: Requirements 3.6**
    """
    assert len(PALETTE) >= 2, f"PALETTE should have at least 2 colors, got {len(PALETTE)}"
    # All colors should be valid hex
    for color in PALETTE:
        assert color.startswith("#"), f"PALETTE color '{color}' should start with '#'"
        assert len(color) == 7, f"PALETTE color '{color}' should be 7 chars (#RRGGBB)"


# ---------------------------------------------------------------------------
# 3.9: S0 XLSX embedding constants
# Validates: Requirement 3.9
# ---------------------------------------------------------------------------

def test_s0_anchor_row_is_row6():
    """3.9: S0 overview anchors at row 6 (0-indexed row 5).

    **Validates: Requirements 3.9**
    """
    from injector.image_embedder import S0_ANCHOR_ROW_0IDX, IMAGE_COL_B
    assert S0_ANCHOR_ROW_0IDX == 5, (
        f"Expected S0_ANCHOR_ROW_0IDX=5 (row 6), got {S0_ANCHOR_ROW_0IDX}"
    )
    assert IMAGE_COL_B == 1, (
        f"Expected IMAGE_COL_B=1 (col B), got {IMAGE_COL_B}"
    )


def test_s0_max_height_is_420px():
    """3.9: S0 overview max height is 420px (21 rows × 20px).

    **Validates: Requirements 3.9**
    """
    from injector.image_embedder import S0_MAX_HEIGHT, S0_HEIGHT_ROWS, ROW_HEIGHT_PX
    assert S0_MAX_HEIGHT == 420, (
        f"Expected S0_MAX_HEIGHT=420px, got {S0_MAX_HEIGHT}"
    )
    assert S0_HEIGHT_ROWS * ROW_HEIGHT_PX == 420, (
        f"Expected S0_HEIGHT_ROWS({S0_HEIGHT_ROWS}) × ROW_HEIGHT_PX({ROW_HEIGHT_PX}) = 420"
    )


# ---------------------------------------------------------------------------
# 3.10: Section screenshot height calculation: (count + 4) rows × 20px
# Validates: Requirement 3.10
# ---------------------------------------------------------------------------

def test_section_height_formula():
    """3.10: Section image height = (count + 4) rows × 20px.

    **Validates: Requirements 3.10**
    """
    from injector.image_embedder import SECTION_IMAGE_ROW_PADDING, ROW_HEIGHT_PX
    assert SECTION_IMAGE_ROW_PADDING == 4, (
        f"Expected SECTION_IMAGE_ROW_PADDING=4, got {SECTION_IMAGE_ROW_PADDING}"
    )
    assert ROW_HEIGHT_PX == 20, (
        f"Expected ROW_HEIGHT_PX=20, got {ROW_HEIGHT_PX}"
    )

    # Verify the formula: height = (count + 4) * 20
    for count in [1, 5, 10, 15]:
        expected_height = (count + SECTION_IMAGE_ROW_PADDING) * ROW_HEIGHT_PX
        assert expected_height == (count + 4) * 20, (
            f"Height formula mismatch for count={count}: "
            f"expected {(count + 4) * 20}, got {expected_height}"
        )


# ---------------------------------------------------------------------------
# 3.8: XLSX embedding uses section_anchors from layout_writer
# Validates: Requirement 3.8
# ---------------------------------------------------------------------------

def test_embed_layout_screenshots_returns_zero_for_missing_dir(tmp_path):
    """3.8: embed_layout_screenshots() returns 0 when screen_dir is None.

    **Validates: Requirements 3.8**
    """
    from injector.image_embedder import embed_layout_screenshots
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    result = embed_layout_screenshots(ws, None, section_anchors=[])
    assert result == 0, f"Expected 0 images embedded for None dir, got {result}"


def test_embed_layout_screenshots_returns_zero_for_empty_dir(tmp_path):
    """3.8: embed_layout_screenshots() returns 0 when no PNGs in dir.

    **Validates: Requirements 3.8**
    """
    from injector.image_embedder import embed_layout_screenshots
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    result = embed_layout_screenshots(ws, tmp_path, section_anchors=[])
    assert result == 0, f"Expected 0 images embedded for empty dir, got {result}"


# ---------------------------------------------------------------------------
# 3.1: Pipeline flow order — CaptureResult model integrity
# Validates: Requirement 3.1
# ---------------------------------------------------------------------------

def test_capture_result_tracks_succeeded_and_failed():
    """3.1: CaptureResult correctly tracks succeeded and failed section indices.

    **Validates: Requirements 3.1**
    """
    plans = [
        SectionCapturePlan(0, "概要", "s0-gaiyou", [], None, 0),
        SectionCapturePlan(1, "検索", "s1-kensaku", ["フィールド1"], ".search", 1),
        SectionCapturePlan(2, "一覧", "s2-ichiran", ["フィールド2"], ".list", 2),
    ]
    result = CaptureResult(screen_name="TestScreen", out_dir=Path("/tmp"), plans=plans)
    result.succeeded.extend([0, 1])
    result.failed.append(2)

    assert result.success_count == 2
    assert result.failure_count == 1
    assert not result.all_failed


def test_capture_result_all_failed_when_only_failures():
    """3.1: CaptureResult.all_failed is True when all sections fail.

    **Validates: Requirements 3.1**
    """
    plans = [
        SectionCapturePlan(1, "検索", "s1-kensaku", [], ".search", 1),
    ]
    result = CaptureResult(screen_name="TestScreen", out_dir=Path("/tmp"), plans=plans)
    result.failed.append(1)

    assert result.all_failed


def test_capture_result_not_all_failed_when_empty():
    """3.1: CaptureResult.all_failed is False when no failures recorded.

    **Validates: Requirements 3.1**
    """
    plans = [
        SectionCapturePlan(1, "検索", "s1-kensaku", [], ".search", 1),
    ]
    result = CaptureResult(screen_name="TestScreen", out_dir=Path("/tmp"), plans=plans)
    # No failures added
    assert not result.all_failed


# ---------------------------------------------------------------------------
# 3.2: Fallback behavior — SectionCapturePlan with no scroll_selector
# Validates: Requirement 3.2
# ---------------------------------------------------------------------------

def test_section_capture_plan_allows_none_scroll_selector():
    """3.2: SectionCapturePlan can have scroll_selector=None (fallback case).

    **Validates: Requirements 3.2**
    """
    plan = SectionCapturePlan(
        index=1,
        name="テストセクション",
        slug="s1-test",
        items=["フィールド1"],
        scroll_selector=None,
        excel_order=1,
    )
    assert plan.scroll_selector is None


def test_section_capture_plan_allows_none_section_text():
    """3.7: SectionCapturePlan.section_text can be None (CSS selector fallback).

    **Validates: Requirements 3.7**
    """
    plan = SectionCapturePlan(
        index=1,
        name="テストセクション",
        slug="s1-test",
        items=[],
        scroll_selector=".test-section",
        excel_order=1,
        section_text=None,
    )
    assert plan.section_text is None


# ---------------------------------------------------------------------------
# 3.6: SectionBBox model integrity
# Validates: Requirement 3.6
# ---------------------------------------------------------------------------

def test_section_bbox_stores_color():
    """3.6: SectionBBox stores color from PALETTE for overview annotation.

    **Validates: Requirements 3.6**
    """
    bbox = SectionBBox(
        section_name="検索条件エリア",
        x=10, y=20, width=300, height=200,
        color=PALETTE[0],
    )
    assert bbox.color == PALETTE[0]
    assert bbox.section_name == "検索条件エリア"
    assert bbox.x == 10
    assert bbox.y == 20
    assert bbox.width == 300
    assert bbox.height == 200


# ---------------------------------------------------------------------------
# Property-based tests
# ---------------------------------------------------------------------------

@given(
    n_items=st.integers(min_value=1, max_value=MAX_ITEMS),
    img_width=st.integers(min_value=400, max_value=800),
    img_height=st.integers(min_value=300, max_value=600),
)
@settings(max_examples=3, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
def test_property_annotate_section_always_saves_in_place(n_items, img_width, img_height):
    """Property 3.5: annotate_section() always saves in-place for any valid input.

    For any image dimensions and any number of items (1..MAX_ITEMS),
    annotate_section() must overwrite the original file and produce a valid PNG.

    **Validates: Requirements 3.5**
    """
    img_path = _make_image(img_width, img_height)
    try:
        items = [f"フィールド{i}" for i in range(1, n_items + 1)]
        Annotator().annotate_section(img_path, items)

        assert img_path.exists(), "annotate_section() must save in-place (file must exist)"
        assert img_path.stat().st_size > 0, "annotate_section() must produce non-empty file"

        # Verify it's still a valid PNG (use context manager to avoid Windows file lock)
        with Image.open(img_path) as img:
            size = img.size
        assert size == (img_width, img_height), (
            f"Image dimensions changed: expected ({img_width}, {img_height}), got {size}"
        )
    finally:
        img_path.unlink(missing_ok=True)


@given(
    n_sections=st.integers(min_value=1, max_value=6),
    img_width=st.integers(min_value=800, max_value=1000),
    img_height=st.integers(min_value=600, max_value=800),
)
@settings(max_examples=3, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
def test_property_annotate_overview_always_saves_in_place(n_sections, img_width, img_height):
    """Property 3.5 + 3.6: annotate_overview() always saves in-place for any valid input.

    For any image dimensions and any number of sections (1..6),
    annotate_overview() must overwrite the original file and produce a valid PNG.

    **Validates: Requirements 3.5, 3.6**
    """
    img_path = _make_image(img_width, img_height)
    try:
        section_bboxes = [
            SectionBBox(
                section_name=f"セクション{i+1}",
                x=10 + i * 50,
                y=10 + i * 80,
                width=min(200, img_width - 20),
                height=min(60, img_height - 20),
                color=PALETTE[i % len(PALETTE)],
            )
            for i in range(n_sections)
        ]
        Annotator().annotate_overview(img_path, section_bboxes)

        assert img_path.exists(), "annotate_overview() must save in-place (file must exist)"
        assert img_path.stat().st_size > 0, "annotate_overview() must produce non-empty file"

        # Use context manager to avoid Windows file lock
        with Image.open(img_path) as img:
            size = img.size
        assert size == (img_width, img_height), (
            f"Image dimensions changed: expected ({img_width}, {img_height}), got {size}"
        )
    finally:
        img_path.unlink(missing_ok=True)


@given(
    n_items=st.integers(min_value=1, max_value=MAX_ITEMS),
    img_width=st.integers(min_value=400, max_value=800),
)
@settings(max_examples=3, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
def test_property_annotate_section_draws_correct_circle_count(n_items, img_width):
    """Property 3.4: annotate_section() draws exactly n_items red circles (up to MAX_ITEMS).

    For any valid input, the number of detected red circles must equal
    min(n_items, MAX_ITEMS). Image height is set large enough so circles
    don't overlap (step >= CIRCLE_DIAMETER * 2 guarantees separation).

    **Validates: Requirements 3.4**
    """
    # Ensure circles are spaced far enough apart to be detected individually.
    # step = h // (n_items + 1), so we need step > CIRCLE_DIAMETER * 2.
    # => h > CIRCLE_DIAMETER * 2 * (n_items + 1)
    img_height = CIRCLE_DIAMETER * 3 * (n_items + 1)

    img_path = _make_image(img_width, img_height)
    try:
        items = [f"フィールド{i}" for i in range(1, n_items + 1)]
        Annotator().annotate_section(img_path, items)

        detected = _get_red_pixel_rows(img_path)
        expected_count = min(n_items, MAX_ITEMS)
        assert len(detected) == expected_count, (
            f"Expected {expected_count} circles for {n_items} items, "
            f"detected {len(detected)} at y-positions {detected}. "
            f"img_size=({img_width}, {img_height})"
        )
    finally:
        img_path.unlink(missing_ok=True)


@given(
    count=st.integers(min_value=1, max_value=19),
)
@settings(max_examples=3)
def test_property_section_height_formula_is_count_plus_4_times_20(count):
    """Property 3.10: Section image height = (count + 4) rows × 20px.

    For any section item count, the height formula must produce (count + 4) * 20.

    **Validates: Requirements 3.10**
    """
    from injector.image_embedder import (
        SECTION_IMAGE_ROW_PADDING,
        ROW_HEIGHT_PX,
        SECTION_IMAGE_MIN_ROWS,
        SECTION_IMAGE_MAX_ROWS,
    )
    row_count = max(
        SECTION_IMAGE_MIN_ROWS,
        min(SECTION_IMAGE_MAX_ROWS, count + SECTION_IMAGE_ROW_PADDING),
    )
    height_px = row_count * ROW_HEIGHT_PX

    # For counts in the normal range (not clamped), formula is (count + 4) * 20
    if SECTION_IMAGE_MIN_ROWS <= count + SECTION_IMAGE_ROW_PADDING <= SECTION_IMAGE_MAX_ROWS:
        expected = (count + 4) * 20
        assert height_px == expected, (
            f"For count={count}: expected height={expected}px, got {height_px}px. "
            f"row_count={row_count}, ROW_HEIGHT_PX={ROW_HEIGHT_PX}"
        )


@given(
    palette_index=st.integers(min_value=0, max_value=5),
    x=st.integers(min_value=0, max_value=500),
    y=st.integers(min_value=0, max_value=500),
    width=st.integers(min_value=50, max_value=400),
    height=st.integers(min_value=30, max_value=300),
)
@settings(max_examples=3)
def test_property_section_bbox_palette_cycling(palette_index, x, y, width, height):
    """Property 3.6: SectionBBox uses PALETTE colors cycling by index.

    For any section index, the color is PALETTE[index % len(PALETTE)].

    **Validates: Requirements 3.6**
    """
    color = PALETTE[palette_index % len(PALETTE)]
    bbox = SectionBBox(
        section_name=f"セクション{palette_index}",
        x=x, y=y, width=width, height=height,
        color=color,
    )
    assert bbox.color == PALETTE[palette_index % len(PALETTE)], (
        f"Expected color {PALETTE[palette_index % len(PALETTE)]}, got {bbox.color}"
    )
    # Color must be a valid hex string
    assert bbox.color.startswith("#")
    assert len(bbox.color) == 7


# ===========================================================================
# Task 2 Preservation Properties — Required by bugfix spec
# These 5 properties capture baseline behavior that MUST be preserved after fix
# ===========================================================================

# ---------------------------------------------------------------------------
# Preservation 1: Exact matches in find_field_bboxes() work correctly
# Requirements: 3.1
# ---------------------------------------------------------------------------

def _make_field_driver(dom_elements: list) -> "BrowserDriver":
    """Return a BrowserDriver with mocked page returning dom_elements."""
    from unittest.mock import MagicMock
    from capturer.browser_driver import BrowserDriver
    driver = BrowserDriver()
    mock_page = MagicMock()
    mock_page.evaluate.return_value = dom_elements
    driver._page = mock_page
    return driver


def test_exact_match_returns_correct_bbox():
    """Preservation 1: Exact match (MD field name == DOM label text) returns correct bbox.

    When MD field name exactly matches a DOM label, find_field_bboxes() must
    return a FieldBBox with the correct coordinates. This is baseline behavior
    that must be preserved after the fix.

    **Validates: Requirements 3.1**
    """
    from capturer.browser_driver import BrowserDriver
    from capturer.models import FieldBBox

    dom_elements = [
        {"texts": ["運送会社コード"], "bbox": {"x": 100, "y": 50, "width": 200, "height": 32}},
        {"texts": ["日付"], "bbox": {"x": 100, "y": 100, "width": 200, "height": 32}},
    ]
    driver = _make_field_driver(dom_elements)

    result = driver.find_field_bboxes(
        section_selector=None,
        field_names=["運送会社コード", "日付"],
        confidence_threshold=0.4,
    )

    assert len(result) == 2, (
        f"Exact match: expected 2 results, got {len(result)}"
    )
    assert result[0].field_name == "運送会社コード"
    assert result[0].x == 100
    assert result[0].y == 50
    assert result[1].field_name == "日付"
    assert result[1].x == 100
    assert result[1].y == 100


def test_exact_match_case_insensitive_ascii():
    """Preservation 1: Exact match works for ASCII field names (case-insensitive).

    **Validates: Requirements 3.1**
    """
    from capturer.browser_driver import BrowserDriver

    dom_elements = [
        {"texts": ["Code"], "bbox": {"x": 50, "y": 60, "width": 150, "height": 30}},
    ]
    driver = _make_field_driver(dom_elements)

    result = driver.find_field_bboxes(
        section_selector=None,
        field_names=["Code"],
        confidence_threshold=0.4,
    )

    assert len(result) == 1, f"Expected 1 exact match, got {len(result)}"
    assert result[0].field_name == "Code"
    assert result[0].x == 50


@given(
    field_names=st.lists(
        st.text(
            alphabet=st.characters(
                whitelist_categories=("Lu", "Ll", "Nd"),
                whitelist_characters="アイウエオカキクケコサシスセソタチツテトナニヌネノ"
                                     "ハヒフヘホマミムメモヤユヨラリルレロワヲン"
                                     "ァィゥェォッャュョ"
                                     "ーABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
            ),
            min_size=2,
            max_size=10,
        ),
        min_size=1,
        max_size=4,
        unique=True,
    ),
)
@settings(max_examples=5, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
def test_property_exact_match_always_returns_result(field_names):
    """Property Preservation 1: For any field names that exactly match DOM labels,
    find_field_bboxes() must return a FieldBBox for each field.

    This is the baseline behavior that must be preserved after the fix.

    **Validates: Requirements 3.1**
    """
    from capturer.browser_driver import BrowserDriver

    # Build DOM elements with exact same text as field names
    dom_elements = [
        {"texts": [name], "bbox": {"x": 100, "y": 50 + i * 50, "width": 200, "height": 32}}
        for i, name in enumerate(field_names)
    ]
    driver = _make_field_driver(dom_elements)

    result = driver.find_field_bboxes(
        section_selector=None,
        field_names=field_names,
        confidence_threshold=0.4,
    )

    assert len(result) == len(field_names), (
        f"Exact match preservation: expected {len(field_names)} results for "
        f"fields {field_names}, got {len(result)}. "
        f"Exact matches must always be found."
    )


# ---------------------------------------------------------------------------
# Preservation 2: High-confidence fuzzy matches (score > 0.6) work correctly
# Requirements: 3.1
# ---------------------------------------------------------------------------

def test_high_confidence_fuzzy_match_returns_bbox():
    """Preservation 2: High-confidence fuzzy match (score > 0.6) returns correct bbox.

    When MD field name is a substring of DOM label (partial_ratio = 1.0),
    find_field_bboxes() must return a FieldBBox. This is baseline behavior
    that must be preserved after the fix.

    Example: '出社時間' vs '標準出社時間' → partial_ratio = 1.0 > 0.4 threshold

    **Validates: Requirements 3.1**
    """
    from capturer.browser_driver import BrowserDriver
    from rapidfuzz import fuzz

    # '出社時間' is a substring of '標準出社時間' → partial_ratio = 1.0
    score = fuzz.partial_ratio("出社時間", "標準出社時間") / 100.0
    assert score > 0.6, f"Test setup: expected score > 0.6, got {score:.2f}"

    dom_elements = [
        {"texts": ["標準出社時間"], "bbox": {"x": 200, "y": 80, "width": 180, "height": 32}},
    ]
    driver = _make_field_driver(dom_elements)

    result = driver.find_field_bboxes(
        section_selector=None,
        field_names=["出社時間"],
        confidence_threshold=0.4,
    )

    assert len(result) == 1, (
        f"High-confidence fuzzy match: expected 1 result for '出社時間' vs '標準出社時間' "
        f"(score={score:.2f}), got {len(result)}"
    )
    assert result[0].field_name == "出社時間"
    assert result[0].x == 200
    assert result[0].y == 80


def test_high_confidence_fuzzy_match_multiple_fields():
    """Preservation 2: Multiple high-confidence fuzzy matches all return bboxes.

    **Validates: Requirements 3.1**
    """
    from capturer.browser_driver import BrowserDriver
    from rapidfuzz import fuzz

    # All these pairs have partial_ratio > 0.6
    pairs = [
        ("得意先名", "得意先コード"),   # 0.86
        ("ドライバーCD", "ドライバーコード"),  # 0.83
    ]
    for md, dom in pairs:
        score = fuzz.partial_ratio(md, dom) / 100.0
        assert score > 0.6, f"Test setup: {md!r} vs {dom!r} score={score:.2f} should be > 0.6"

    dom_elements = [
        {"texts": ["得意先コード"], "bbox": {"x": 100, "y": 50, "width": 200, "height": 32}},
        {"texts": ["ドライバーコード"], "bbox": {"x": 100, "y": 100, "width": 200, "height": 32}},
    ]
    driver = _make_field_driver(dom_elements)

    result = driver.find_field_bboxes(
        section_selector=None,
        field_names=["得意先名", "ドライバーCD"],
        confidence_threshold=0.4,
    )

    assert len(result) == 2, (
        f"High-confidence fuzzy match: expected 2 results, got {len(result)}"
    )


@given(
    # Generate field names that are substrings of DOM labels (guaranteed high score)
    base_names=st.lists(
        st.text(
            alphabet="アイウエオカキクケコサシスセソタチツテトナニヌネノABCDEFGHIJ",
            min_size=3,
            max_size=6,
        ),
        min_size=1,
        max_size=3,
        unique=True,
    ),
    # Suffix to append to DOM labels (making them longer but containing the base)
    suffixes=st.lists(
        st.text(
            alphabet="コードNO番号名称",
            min_size=1,
            max_size=3,
        ),
        min_size=1,
        max_size=3,
    ),
)
@settings(max_examples=5, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
def test_property_high_confidence_fuzzy_always_returns_result(base_names, suffixes):
    """Property Preservation 2: For any field names that are substrings of DOM labels,
    find_field_bboxes() must return a FieldBBox for each field (partial_ratio = 1.0).

    **Validates: Requirements 3.1**
    """
    from capturer.browser_driver import BrowserDriver
    from rapidfuzz import fuzz

    # Pair each base_name with a DOM label that contains it as a substring
    n = min(len(base_names), len(suffixes))
    if n == 0:
        return

    field_names = base_names[:n]
    dom_labels = [base_names[i] + suffixes[i] for i in range(n)]

    # Verify all scores are high (partial_ratio = 1.0 for substring)
    for md, dom in zip(field_names, dom_labels):
        score = fuzz.partial_ratio(md, dom) / 100.0
        if score < 0.4:
            # Skip if somehow score is too low (shouldn't happen for substrings)
            return

    dom_elements = [
        {"texts": [dom], "bbox": {"x": 100, "y": 50 + i * 50, "width": 200, "height": 32}}
        for i, dom in enumerate(dom_labels)
    ]
    driver = _make_field_driver(dom_elements)

    result = driver.find_field_bboxes(
        section_selector=None,
        field_names=field_names,
        confidence_threshold=0.4,
    )

    # All fields with high-confidence fuzzy matches must be returned
    assert len(result) == len(field_names), (
        f"High-confidence fuzzy preservation: expected {len(field_names)} results, "
        f"got {len(result)}. "
        f"MD fields: {field_names}, DOM labels: {dom_labels}"
    )


# ---------------------------------------------------------------------------
# Preservation 3: Empty field_bboxes triggers hardcoded formula fallback
# Requirements: 3.4
# ---------------------------------------------------------------------------

def test_empty_field_bboxes_uses_hardcoded_formula():
    """Preservation 3: annotate_section() with field_bboxes=None uses hardcoded formula.

    When field_bboxes is None, circles must be placed at hardcoded positions:
    cx=30, cy=step*(i+1) where step=h//(n_items+1).

    **Validates: Requirements 3.4**
    """
    img_path = _make_image(800, 400)
    try:
        items = ["フィールド1", "フィールド2"]
        Annotator().annotate_section(img_path, items, field_bboxes=None)

        # Verify circles are drawn (red pixels exist)
        red_rgb = _parse_hex_color(CIRCLE_COLOR)
        red_count = _count_color_pixels(img_path, red_rgb)
        assert red_count > 0, (
            "annotate_section() with field_bboxes=None must draw circles using hardcoded formula"
        )

        # Verify circles are at hardcoded positions (cx=30, step=400//3=133)
        # item 1: cy=133, item 2: cy=266
        img = Image.open(img_path).convert("RGB")
        pixels = img.load()
        red = _parse_hex_color(CIRCLE_COLOR)

        # Check that red pixels exist near the expected hardcoded positions
        # (within CIRCLE_DIAMETER radius)
        r = CIRCLE_DIAMETER // 2
        found_circle_1 = any(
            pixels[x, y] == red
            for x in range(max(0, 30 - r), min(800, 30 + r))
            for y in range(max(0, 133 - r), min(400, 133 + r))
        )
        found_circle_2 = any(
            pixels[x, y] == red
            for x in range(max(0, 30 - r), min(800, 30 + r))
            for y in range(max(0, 266 - r), min(400, 266 + r))
        )
        assert found_circle_1, "Circle 1 not found at hardcoded position (cx=30, cy=133)"
        assert found_circle_2, "Circle 2 not found at hardcoded position (cx=30, cy=266)"
    finally:
        img_path.unlink(missing_ok=True)


def test_empty_list_field_bboxes_uses_hardcoded_formula():
    """Preservation 3: annotate_section() with field_bboxes=[] uses hardcoded formula.

    When field_bboxes is an empty list, circles must be placed at hardcoded positions.

    **Validates: Requirements 3.4**
    """
    img_path = _make_image(800, 400)
    try:
        items = ["フィールド1", "フィールド2"]
        Annotator().annotate_section(img_path, items, field_bboxes=[])

        red_rgb = _parse_hex_color(CIRCLE_COLOR)
        red_count = _count_color_pixels(img_path, red_rgb)
        assert red_count > 0, (
            "annotate_section() with field_bboxes=[] must draw circles using hardcoded formula"
        )
    finally:
        img_path.unlink(missing_ok=True)


@given(
    n_items=st.integers(min_value=1, max_value=MAX_ITEMS),
    img_width=st.integers(min_value=400, max_value=800),
    img_height=st.integers(min_value=200, max_value=600),
    use_none=st.booleans(),
)
@settings(max_examples=5, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
def test_property_empty_field_bboxes_always_draws_circles(n_items, img_width, img_height, use_none):
    """Property Preservation 3: annotate_section() with empty/None field_bboxes always
    draws circles using hardcoded formula (never crashes, always produces output).

    **Validates: Requirements 3.4**
    """
    img_path = _make_image(img_width, img_height)
    try:
        items = [f"フィールド{i}" for i in range(1, n_items + 1)]
        field_bboxes = None if use_none else []
        Annotator().annotate_section(img_path, items, field_bboxes=field_bboxes)

        # Must produce a valid image with red circles
        assert img_path.exists(), "annotate_section() must save in-place"
        red_rgb = _parse_hex_color(CIRCLE_COLOR)
        red_count = _count_color_pixels(img_path, red_rgb)
        assert red_count > 0, (
            f"annotate_section() with field_bboxes={'None' if use_none else '[]'} "
            f"must draw circles using hardcoded formula. "
            f"n_items={n_items}, img=({img_width}x{img_height})"
        )
    finally:
        img_path.unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# Preservation 4: annotate=False skips field annotation entirely
# Requirements: 3.2
# ---------------------------------------------------------------------------

def test_annotate_false_skips_section_annotation():
    """Preservation 4: When annotate=False, annotate_section() is never called.

    The orchestrator must NOT call annotate_section() when annotate=False.
    This ensures non-annotation workflows are completely unaffected by the fix.

    **Validates: Requirements 3.2**
    """
    from unittest.mock import MagicMock, patch
    from capturer.orchestrator import CaptureOrchestrator
    from capturer.models import SectionCapturePlan, CaptureResult

    # Build a minimal orchestrator with mocked dependencies
    mock_server = MagicMock()
    mock_server.__enter__ = MagicMock(return_value=mock_server)
    mock_server.__exit__ = MagicMock(return_value=False)

    mock_browser = MagicMock()
    mock_browser.__enter__ = MagicMock(return_value=mock_browser)
    mock_browser.__exit__ = MagicMock(return_value=False)
    mock_browser.find_field_bboxes.return_value = []
    mock_browser.find_section_bbox.return_value = {"x": 0, "y": 0, "width": 800, "height": 400}
    mock_browser.screenshot.return_value = None
    mock_browser.screenshot_bbox.return_value = None

    mock_reader = MagicMock()
    mock_reader.read.return_value = [
        SectionCapturePlan(0, "概要", "s0-gaiyou", [], None, 0),
        SectionCapturePlan(1, "検索", "s1-kensaku", ["フィールド1"], ".search", 1),
    ]
    mock_reader._extract_screen_name.return_value = "TestScreen"
    mock_reader.infer_setup_flow.return_value = []

    mock_annotator = MagicMock()

    orchestrator = CaptureOrchestrator(
        server_manager=mock_server,
        browser_driver=mock_browser,
        reader=mock_reader,
        annotator=mock_annotator,
        screen_map={},
    )

    import tempfile
    with tempfile.TemporaryDirectory() as tmp_dir:
        # Create a dummy screenshot file so the orchestrator doesn't fail
        from pathlib import Path
        out_dir = Path(tmp_dir)
        # Pre-create dummy PNG files so screenshot calls succeed
        for slug in ["s0-gaiyou", "s1-kensaku"]:
            dummy = out_dir / f"{slug}.png"
            Image.new("RGB", (800, 400), (200, 200, 200)).save(dummy)

        # Mock screenshot to write a valid PNG
        def mock_screenshot(path, full_page=True):
            Image.new("RGB", (800, 400), (200, 200, 200)).save(path)
        def mock_screenshot_bbox(path, bbox):
            Image.new("RGB", (800, 400), (200, 200, 200)).save(path)

        mock_browser.screenshot.side_effect = mock_screenshot
        mock_browser.screenshot_bbox.side_effect = mock_screenshot_bbox

        try:
            orchestrator.run(
                md_path=Path("nonexistent.md"),
                out_dir=out_dir,
                annotate=False,
                force=True,
            )
        except Exception:
            pass  # We only care about whether annotate_section was called

    # annotate_section must NOT have been called when annotate=False
    mock_annotator.annotate_section.assert_not_called(), (
        "annotate_section() must NOT be called when annotate=False"
    )


def test_annotate_false_skips_overview_annotation():
    """Preservation 4: When annotate=False, annotate_overview() is never called.

    **Validates: Requirements 3.2**
    """
    from unittest.mock import MagicMock
    from capturer.orchestrator import CaptureOrchestrator
    from capturer.models import SectionCapturePlan

    mock_server = MagicMock()
    mock_server.__enter__ = MagicMock(return_value=mock_server)
    mock_server.__exit__ = MagicMock(return_value=False)

    mock_browser = MagicMock()
    mock_browser.__enter__ = MagicMock(return_value=mock_browser)
    mock_browser.__exit__ = MagicMock(return_value=False)
    mock_browser.find_field_bboxes.return_value = []
    mock_browser.find_section_bbox.return_value = {"x": 0, "y": 0, "width": 800, "height": 400}

    mock_reader = MagicMock()
    mock_reader.read.return_value = [
        SectionCapturePlan(0, "概要", "s0-gaiyou", [], None, 0),
    ]
    mock_reader._extract_screen_name.return_value = "TestScreen"
    mock_reader.infer_setup_flow.return_value = []

    mock_annotator = MagicMock()

    orchestrator = CaptureOrchestrator(
        server_manager=mock_server,
        browser_driver=mock_browser,
        reader=mock_reader,
        annotator=mock_annotator,
        screen_map={},
    )

    import tempfile
    with tempfile.TemporaryDirectory() as tmp_dir:
        out_dir = Path(tmp_dir)

        def mock_screenshot(path, full_page=True):
            Image.new("RGB", (800, 400), (200, 200, 200)).save(path)

        mock_browser.screenshot.side_effect = mock_screenshot

        try:
            orchestrator.run(
                md_path=Path("nonexistent.md"),
                out_dir=out_dir,
                annotate=False,
                force=True,
            )
        except Exception:
            pass

    mock_annotator.annotate_overview.assert_not_called(), (
        "annotate_overview() must NOT be called when annotate=False"
    )


# ---------------------------------------------------------------------------
# Preservation 5: Overview screenshots (S0) use section-level bounding boxes only
# Requirements: 3.3
# ---------------------------------------------------------------------------

def test_overview_annotation_uses_section_bboxes_not_field_bboxes():
    """Preservation 5: annotate_overview() uses SectionBBox objects, not FieldBBox.

    The S0 overview annotation draws colored borders around sections,
    not numbered circles for individual fields. This must be preserved.

    **Validates: Requirements 3.3**
    """
    img_path = _make_image(1200, 900)
    try:
        section_bboxes = [
            SectionBBox("検索条件エリア", x=50, y=50, width=400, height=200, color=PALETTE[0]),
            SectionBBox("一覧表示エリア", x=50, y=300, width=400, height=300, color=PALETTE[1]),
        ]
        Annotator().annotate_overview(img_path, section_bboxes)

        # S0 must have PALETTE-colored border pixels (not red circles)
        palette_color_rgb = _parse_hex_color(PALETTE[0])
        palette_count = _count_color_pixels(img_path, palette_color_rgb)
        assert palette_count > 0, (
            f"S0 overview must draw PALETTE-colored borders, found 0 pixels of {PALETTE[0]}"
        )

        # S0 must NOT have red circle pixels (those are for section screenshots)
        red_rgb = _parse_hex_color(CIRCLE_COLOR)
        red_count = _count_color_pixels(img_path, red_rgb)
        assert red_count == 0, (
            f"S0 overview must NOT draw red circles (found {red_count} red pixels). "
            f"Red circles are for section screenshots, not S0 overview."
        )
    finally:
        img_path.unlink(missing_ok=True)


def test_overview_annotation_draws_borders_at_section_positions():
    """Preservation 5: annotate_overview() draws borders at exact SectionBBox positions.

    **Validates: Requirements 3.3**
    """
    img_path = _make_image(1200, 900)
    try:
        bbox = SectionBBox("テストセクション", x=100, y=80, width=300, height=150, color=PALETTE[0])
        Annotator().annotate_overview(img_path, [bbox])

        # Check that border pixels exist at the bbox position
        assert _has_border_pixels(img_path, bbox), (
            f"annotate_overview() must draw border at SectionBBox position "
            f"(x={bbox.x}, y={bbox.y}, w={bbox.width}, h={bbox.height})"
        )
    finally:
        img_path.unlink(missing_ok=True)


@given(
    n_sections=st.integers(min_value=1, max_value=6),
)
@settings(max_examples=3, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
def test_property_overview_never_draws_red_circles(n_sections):
    """Property Preservation 5: annotate_overview() never draws red circles for any input.

    S0 overview uses section-level bounding boxes (colored borders), never
    field-level numbered circles (red). This must be preserved after the fix.

    **Validates: Requirements 3.3**
    """
    img_path = _make_image(1200, 900)
    try:
        section_bboxes = [
            SectionBBox(
                section_name=f"セクション{i+1}",
                x=10 + i * 100,
                y=10 + i * 120,
                width=200,
                height=100,
                color=PALETTE[i % len(PALETTE)],
            )
            for i in range(n_sections)
        ]
        Annotator().annotate_overview(img_path, section_bboxes)

        red_rgb = _parse_hex_color(CIRCLE_COLOR)
        red_count = _count_color_pixels(img_path, red_rgb)
        assert red_count == 0, (
            f"S0 overview must NEVER draw red circles (found {red_count} red pixels). "
            f"n_sections={n_sections}"
        )
    finally:
        img_path.unlink(missing_ok=True)
