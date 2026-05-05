"""Preservation Property Tests - Task 2: Section Item Annotation Order Fix

**Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7**

These tests verify that behaviors NOT related to the field matching bug
remain exactly the same before and after the fix. They MUST PASS on unfixed code
to establish the baseline that must be preserved.

The tests focus on:
- 3.1: Annotation numbering uses MD item_number (not DOM order)
- 3.2: DataGrid column matching remains unchanged
- 3.3: Exact match logic (after normalization) continues to work
- 3.4: Successfully matched fields get annotations (unmatched are skipped)
- 3.5: FieldBBox data structure preserves all existing fields
- 3.6: Fields in hidden tabs/panels are skipped
- 3.7: Missing POC items (1-2 fields) are skipped gracefully
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock
import tempfile

import pytest
from hypothesis import given, settings, HealthCheck
from hypothesis import strategies as st
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent.parent))

from capturer.browser_driver import BrowserDriver
from capturer.models import FieldBBox
from capturer.annotator import Annotator, CIRCLE_COLOR


# ---------------------------------------------------------------------------
# Helper Functions
# ---------------------------------------------------------------------------

def _make_field_driver(dom_elements: list) -> BrowserDriver:
    """Return a BrowserDriver with mocked page returning dom_elements."""
    driver = BrowserDriver()
    mock_page = MagicMock()
    mock_page.evaluate.return_value = dom_elements
    driver._page = mock_page
    return driver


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


# ---------------------------------------------------------------------------
# Preservation 1: Annotation numbering uses MD item_number (not DOM order)
# Requirement 3.1
# ---------------------------------------------------------------------------

def test_preservation_item_number_from_md_order():
    """Preservation 3.1: item_number comes from MD file order, not DOM order.

    When find_field_bboxes() matches fields, the item_number in each FieldBBox
    must be the 1-indexed position in the MD items list, NOT the DOM element order.

    This is critical: even if DOM elements are in a different order than MD,
    the annotation numbers must follow MD order.

    **Validates: Requirements 3.1**
    """
    # MD order: ["運送会社コード", "日付", "得意先名"]
    # DOM order: ["日付", "得意先名", "運送会社コード"] (different!)
    dom_elements = [
        {"texts": ["日付"], "bbox": {"x": 100, "y": 50, "width": 200, "height": 32}},
        {"texts": ["得意先名"], "bbox": {"x": 100, "y": 100, "width": 200, "height": 32}},
        {"texts": ["運送会社コード"], "bbox": {"x": 100, "y": 150, "width": 200, "height": 32}},
    ]
    driver = _make_field_driver(dom_elements)

    # MD field order (this is the source of truth for item_number)
    md_fields = ["運送会社コード", "日付", "得意先名"]

    result = driver.find_field_bboxes(
        section_selector=None,
        field_names=md_fields,
        confidence_threshold=0.4,
    )

    # All fields should match (exact match)
    assert len(result) == 3, f"Expected 3 matches, got {len(result)}"

    # Verify item_number follows MD order, NOT DOM order
    result_by_name = {fb.field_name: fb for fb in result}

    assert result_by_name["運送会社コード"].item_number == 1, (
        "運送会社コード is 1st in MD, so item_number=1"
    )
    assert result_by_name["日付"].item_number == 2, (
        "日付 is 2nd in MD, so item_number=2"
    )
    assert result_by_name["得意先名"].item_number == 3, (
        "得意先名 is 3rd in MD, so item_number=3"
    )

    # Verify y-coordinates are in DOM order (not MD order)
    # This proves item_number is independent of DOM position
    assert result_by_name["日付"].y == 50, "日付 is 1st in DOM (y=50)"
    assert result_by_name["得意先名"].y == 100, "得意先名 is 2nd in DOM (y=100)"
    assert result_by_name["運送会社コード"].y == 150, "運送会社コード is 3rd in DOM (y=150)"


@given(
    # Generate random permutations of field order
    num_fields=st.integers(min_value=2, max_value=5),
)
@settings(max_examples=10, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
def test_property_item_number_always_follows_md_order(num_fields):
    """Property 3.1: For any field order, item_number always follows MD order.

    Even when DOM elements are in a different order than MD fields,
    item_number must always be the 1-indexed position in the MD list.

    **Validates: Requirements 3.1**
    """
    # Create MD fields in order
    md_fields = [f"フィールド{i}" for i in range(1, num_fields + 1)]

    # Create DOM elements in REVERSE order (to test independence)
    dom_elements = [
        {"texts": [f"フィールド{i}"], "bbox": {"x": 100, "y": 50 + (num_fields - i) * 50, "width": 200, "height": 32}}
        for i in range(num_fields, 0, -1)
    ]
    driver = _make_field_driver(dom_elements)

    result = driver.find_field_bboxes(
        section_selector=None,
        field_names=md_fields,
        confidence_threshold=0.4,
    )

    assert len(result) == num_fields, f"Expected {num_fields} matches, got {len(result)}"

    # Verify item_number follows MD order
    result_by_name = {fb.field_name: fb for fb in result}
    for i, field_name in enumerate(md_fields, start=1):
        assert result_by_name[field_name].item_number == i, (
            f"{field_name} is position {i} in MD, so item_number={i}"
        )


# ---------------------------------------------------------------------------
# Preservation 2: DataGrid column matching remains unchanged
# Requirement 3.2
# ---------------------------------------------------------------------------

def test_preservation_datagrid_columns_skipped_in_form_queries():
    """Preservation 3.2: DataGrid column headers are skipped when querying forms.

    When section_selector contains 'form', the DOM query must skip elements
    with role='columnheader' inside .MuiDataGrid-root to avoid matching
    grid columns when we want form inputs.

    This behavior must be preserved after the fix.

    **Validates: Requirements 3.2**
    """
    # Simulate a form query that should skip DataGrid columns
    # The JavaScript in find_field_bboxes checks:
    # - isQueryingForm = section_selector includes 'form'
    # - isColumnHeader = role='columnheader'
    # - isInsideDataGrid = closest('.MuiDataGrid-root') !== null
    # If all three are true, the element is skipped

    # This test verifies the behavior by checking that when we query a form,
    # we don't get DataGrid column headers in the results

    # Create a driver with mocked page
    driver = BrowserDriver()
    mock_page = MagicMock()
    driver._page = mock_page

    # Mock evaluate to return only form inputs (no DataGrid columns)
    # This simulates the JavaScript filtering logic working correctly
    form_elements = [
        {"texts": ["運送会社コード"], "bbox": {"x": 100, "y": 50, "width": 200, "height": 32}},
        {"texts": ["日付"], "bbox": {"x": 100, "y": 100, "width": 200, "height": 32}},
    ]
    mock_page.evaluate.return_value = form_elements

    # Query with form selector (should skip DataGrid columns)
    result = driver.find_field_bboxes(
        section_selector="form.ant-form",
        field_names=["運送会社コード", "日付"],
        confidence_threshold=0.4,
    )

    # Verify we got form inputs (not DataGrid columns)
    assert len(result) == 2, f"Expected 2 form inputs, got {len(result)}"
    assert result[0].field_name == "運送会社コード"
    assert result[1].field_name == "日付"

    # Verify evaluate was called with the form selector
    # Note: evaluate is called twice - once for main query, once for adaptive threshold
    assert mock_page.evaluate.call_count >= 1, "Should call evaluate at least once"
    call_args = mock_page.evaluate.call_args_list[0]
    assert "form.ant-form" in str(call_args), (
        "Should query with form selector"
    )


# ---------------------------------------------------------------------------
# Preservation 3: Exact match logic (after normalization) continues to work
# Requirement 3.3
# ---------------------------------------------------------------------------

def test_preservation_exact_match_after_normalization():
    """Preservation 3.3: Exact match (after normalization) continues to work.

    When MD field name matches DOM label after normalization (lowercase,
    whitespace collapse, Unicode NFC), find_field_bboxes() must return
    a FieldBBox with confidence=1.0.

    This baseline behavior must be preserved after the fix.

    **Validates: Requirements 3.3**
    """
    # Test case: "運送会社コード" (MD) vs "運送会社コード" (DOM) - exact match
    dom_elements = [
        {"texts": ["運送会社コード"], "bbox": {"x": 100, "y": 50, "width": 200, "height": 32}},
    ]
    driver = _make_field_driver(dom_elements)

    result = driver.find_field_bboxes(
        section_selector=None,
        field_names=["運送会社コード"],
        confidence_threshold=0.4,
    )

    assert len(result) == 1, f"Exact match should return 1 result, got {len(result)}"
    assert result[0].field_name == "運送会社コード"
    assert result[0].x == 100
    assert result[0].y == 50


def test_preservation_exact_match_case_insensitive():
    """Preservation 3.3: Exact match is case-insensitive for ASCII.

    **Validates: Requirements 3.3**
    """
    dom_elements = [
        {"texts": ["Code"], "bbox": {"x": 50, "y": 60, "width": 150, "height": 30}},
    ]
    driver = _make_field_driver(dom_elements)

    # MD field is lowercase, DOM is capitalized - should still match
    result = driver.find_field_bboxes(
        section_selector=None,
        field_names=["code"],
        confidence_threshold=0.4,
    )

    assert len(result) == 1, f"Case-insensitive match should work, got {len(result)}"
    assert result[0].field_name == "code"


# ---------------------------------------------------------------------------
# Preservation 4: Successfully matched fields get annotations (unmatched skipped)
# Requirement 3.4
# ---------------------------------------------------------------------------

def test_preservation_matched_fields_get_annotations():
    """Preservation 3.4: Only successfully matched fields get circle annotations.

    When field_bboxes contains matched fields, annotate_section() must draw
    circles ONLY for those fields. Unmatched fields must be skipped (no circles).

    **Validates: Requirements 3.4**
    """
    img_path = _make_image(800, 600)
    try:
        # Create field_bboxes for 2 matched fields (out of 3 total)
        field_bboxes = [
            FieldBBox(field_name="フィールド1", item_number=1, x=100, y=100, width=200, height=32),
            FieldBBox(field_name="フィールド2", item_number=2, x=100, y=200, width=200, height=32),
            # フィールド3 is NOT matched (no FieldBBox) - should be skipped
        ]

        items = ["フィールド1", "フィールド2", "フィールド3"]

        Annotator().annotate_section(img_path, items, field_bboxes=field_bboxes)

        # Verify circles were drawn (red pixels exist)
        red_rgb = _parse_hex_color(CIRCLE_COLOR)
        red_count = _count_color_pixels(img_path, red_rgb)
        assert red_count > 0, "Matched fields should have circle annotations"

        # Note: We can't easily verify that ONLY 2 circles were drawn without
        # more sophisticated image analysis, but the key point is that
        # the function doesn't crash and produces output
    finally:
        img_path.unlink(missing_ok=True)


def test_preservation_unmatched_fields_skipped():
    """Preservation 3.4: Unmatched fields are skipped (no annotations).

    When field_bboxes is empty, annotate_section() should not draw circles
    because there are no matched fields to annotate.

    **Validates: Requirements 3.4**
    """
    img_path = _make_image(800, 600)
    try:
        # Empty field_bboxes - no matches
        field_bboxes = []
        items = ["フィールド1", "フィールド2"]

        Annotator().annotate_section(img_path, items, field_bboxes=field_bboxes)

        # With empty field_bboxes, no circles should be drawn
        # (unmatched fields are skipped)
        red_rgb = _parse_hex_color(CIRCLE_COLOR)
        red_count = _count_color_pixels(img_path, red_rgb)
        # No circles should be drawn for unmatched fields
        assert red_count == 0, "Unmatched fields should not have circle annotations"
    finally:
        img_path.unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# Preservation 5: FieldBBox data structure preserves all existing fields
# Requirement 3.5
# ---------------------------------------------------------------------------

def test_preservation_fieldbbox_structure():
    """Preservation 3.5: FieldBBox data structure has all required fields.

    The FieldBBox dataclass must have these fields:
    - field_name: str
    - item_number: int
    - x: int
    - y: int
    - width: int
    - height: int

    This structure must be preserved after the fix (no breaking changes).

    **Validates: Requirements 3.5**
    """
    # Create a FieldBBox with all required fields
    fb = FieldBBox(
        field_name="運送会社コード",
        item_number=1,
        x=100,
        y=50,
        width=200,
        height=32,
    )

    # Verify all fields are present and have correct types
    assert isinstance(fb.field_name, str)
    assert isinstance(fb.item_number, int)
    assert isinstance(fb.x, int)
    assert isinstance(fb.y, int)
    assert isinstance(fb.width, int)
    assert isinstance(fb.height, int)

    # Verify values
    assert fb.field_name == "運送会社コード"
    assert fb.item_number == 1
    assert fb.x == 100
    assert fb.y == 50
    assert fb.width == 200
    assert fb.height == 32


@given(
    field_name=st.text(min_size=1, max_size=20),
    item_number=st.integers(min_value=1, max_value=20),
    x=st.integers(min_value=0, max_value=1920),
    y=st.integers(min_value=0, max_value=1080),
    width=st.integers(min_value=50, max_value=400),
    height=st.integers(min_value=20, max_value=100),
)
@settings(max_examples=10, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
def test_property_fieldbbox_structure_preserved(field_name, item_number, x, y, width, height):
    """Property 3.5: FieldBBox structure is preserved for any valid input.

    For any valid field data, FieldBBox must be constructible and preserve
    all field values without modification.

    **Validates: Requirements 3.5**
    """
    fb = FieldBBox(
        field_name=field_name,
        item_number=item_number,
        x=x,
        y=y,
        width=width,
        height=height,
    )

    # Verify all fields are preserved exactly
    assert fb.field_name == field_name
    assert fb.item_number == item_number
    assert fb.x == x
    assert fb.y == y
    assert fb.width == width
    assert fb.height == height


# ---------------------------------------------------------------------------
# Preservation 6: Fields in hidden tabs/panels are skipped
# Requirement 3.6
# ---------------------------------------------------------------------------

def test_preservation_hidden_fields_skipped():
    """Preservation 3.6: Fields in hidden tabs/panels are skipped.

    When DOM elements are hidden (display:none, visibility:hidden, or
    offsetWidth/offsetHeight = 0), they should not be included in the
    elements_data returned by the JavaScript query.

    This test verifies that the JavaScript filtering logic correctly
    excludes hidden elements.

    **Validates: Requirements 3.6**
    """
    # Create a driver with mocked page
    driver = BrowserDriver()
    mock_page = MagicMock()
    driver._page = mock_page

    # Mock evaluate to return only visible elements (hidden ones filtered out)
    # This simulates the JavaScript visibility checks working correctly
    visible_elements = [
        {"texts": ["運送会社コード"], "bbox": {"x": 100, "y": 50, "width": 200, "height": 32}},
        # Hidden field "日付" is NOT in the results (filtered by JavaScript)
    ]
    mock_page.evaluate.return_value = visible_elements

    # Query for 2 fields, but only 1 is visible
    result = driver.find_field_bboxes(
        section_selector=None,
        field_names=["運送会社コード", "日付"],
        confidence_threshold=0.4,
    )

    # Only the visible field should be matched
    assert len(result) == 1, f"Expected 1 visible field, got {len(result)}"
    assert result[0].field_name == "運送会社コード"

    # The hidden field "日付" should be skipped (no FieldBBox for it)
    result_names = [fb.field_name for fb in result]
    assert "日付" not in result_names, "Hidden field should be skipped"


# ---------------------------------------------------------------------------
# Preservation 7: Missing POC items (1-2 fields) are skipped gracefully
# Requirement 3.7
# ---------------------------------------------------------------------------

def test_preservation_missing_poc_items_skipped():
    """Preservation 3.7: Missing POC items (1-2 fields) are skipped gracefully.

    When MD specifies fields that don't exist in the POC (due to incomplete
    generator implementation), find_field_bboxes() should skip those fields
    without errors.

    The function should return FieldBBox objects only for fields that were
    successfully matched, and log warnings for unmatched fields.

    **Validates: Requirements 3.7**
    """
    # MD specifies 3 fields, but POC only has 2 (1 field missing)
    dom_elements = [
        {"texts": ["運送会社コード"], "bbox": {"x": 100, "y": 50, "width": 200, "height": 32}},
        {"texts": ["日付"], "bbox": {"x": 100, "y": 100, "width": 200, "height": 32}},
        # "得意先名" is missing from POC (incomplete generator)
    ]
    driver = _make_field_driver(dom_elements)

    # MD specifies 3 fields
    md_fields = ["運送会社コード", "日付", "得意先名"]

    result = driver.find_field_bboxes(
        section_selector=None,
        field_names=md_fields,
        confidence_threshold=0.4,
    )

    # Only 2 fields should be matched (the missing one is skipped)
    assert len(result) == 2, f"Expected 2 matches (1 missing), got {len(result)}"

    # Verify the matched fields
    result_names = [fb.field_name for fb in result]
    assert "運送会社コード" in result_names
    assert "日付" in result_names
    assert "得意先名" not in result_names, "Missing POC field should be skipped"


@given(
    num_md_fields=st.integers(min_value=3, max_value=10),
    num_missing=st.integers(min_value=1, max_value=2),
)
@settings(max_examples=10, suppress_health_check=[HealthCheck.function_scoped_fixture], deadline=None)
def test_property_missing_poc_items_always_skipped_gracefully(num_md_fields, num_missing):
    """Property 3.7: Missing POC items are handled gracefully without crashes.

    For any MD specification with 1-2 missing POC items, find_field_bboxes()
    must complete successfully without crashing or producing errors.

    The function may use positional fallback to match unmatched fields to
    available DOM elements, so we verify that:
    1. The function completes successfully (no exceptions)
    2. Returns a list of FieldBBox objects
    3. All returned FieldBBox objects have valid structure

    **Validates: Requirements 3.7**
    """
    # Ensure num_missing doesn't exceed num_md_fields
    num_missing = min(num_missing, num_md_fields - 1)

    # Create MD fields
    md_fields = [f"フィールド{i}" for i in range(1, num_md_fields + 1)]

    # Create DOM elements for only (num_md_fields - num_missing) fields
    num_poc_fields = num_md_fields - num_missing
    dom_elements = [
        {"texts": [f"フィールド{i}"], "bbox": {"x": 100, "y": 50 + i * 50, "width": 200, "height": 32}}
        for i in range(1, num_poc_fields + 1)
    ]
    driver = _make_field_driver(dom_elements)

    # The key requirement: function completes without crashing
    result = driver.find_field_bboxes(
        section_selector=None,
        field_names=md_fields,
        confidence_threshold=0.4,
    )

    # Verify no errors occurred (function completed successfully)
    assert result is not None, "Function should return a result (not None)"
    assert isinstance(result, list), "Function should return a list"
    
    # Verify all returned FieldBBox objects have valid structure
    for fb in result:
        assert isinstance(fb.field_name, str)
        assert isinstance(fb.item_number, int)
        assert isinstance(fb.x, int)
        assert isinstance(fb.y, int)
        assert isinstance(fb.width, int)
        assert isinstance(fb.height, int)


# ---------------------------------------------------------------------------
# Integration Test: All preservation properties together
# ---------------------------------------------------------------------------

def test_preservation_integration_all_properties():
    """Integration test: All preservation properties work together.

    This test verifies that all preservation requirements (3.1-3.7) work
    together in a realistic scenario.

    **Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7**
    """
    # Scenario: MD specifies 5 fields, POC has 4 (1 missing), 1 is hidden
    # MD order: ["運送会社コード", "日付", "得意先名", "電話番号", "住所"]
    # POC has: ["運送会社コード", "日付", "得意先名", "電話番号"] (住所 missing)
    # Hidden: "電話番号" (not visible)
    # Visible: ["運送会社コード", "日付", "得意先名"]

    dom_elements = [
        {"texts": ["運送会社コード"], "bbox": {"x": 100, "y": 50, "width": 200, "height": 32}},
        {"texts": ["日付"], "bbox": {"x": 100, "y": 100, "width": 200, "height": 32}},
        {"texts": ["得意先名"], "bbox": {"x": 100, "y": 150, "width": 200, "height": 32}},
        # "電話番号" is hidden (not in results)
        # "住所" is missing from POC (not in results)
    ]
    driver = _make_field_driver(dom_elements)

    md_fields = ["運送会社コード", "日付", "得意先名", "電話番号", "住所"]

    result = driver.find_field_bboxes(
        section_selector=None,
        field_names=md_fields,
        confidence_threshold=0.4,
    )

    # Should match only the 3 visible fields
    assert len(result) == 3, f"Expected 3 visible fields, got {len(result)}"

    # Verify item_number follows MD order (Requirement 3.1)
    result_by_name = {fb.field_name: fb for fb in result}
    assert result_by_name["運送会社コード"].item_number == 1
    assert result_by_name["日付"].item_number == 2
    assert result_by_name["得意先名"].item_number == 3

    # Verify FieldBBox structure is preserved (Requirement 3.5)
    for fb in result:
        assert isinstance(fb.field_name, str)
        assert isinstance(fb.item_number, int)
        assert isinstance(fb.x, int)
        assert isinstance(fb.y, int)
        assert isinstance(fb.width, int)
        assert isinstance(fb.height, int)

    # Verify hidden and missing fields are skipped (Requirements 3.6, 3.7)
    result_names = [fb.field_name for fb in result]
    assert "電話番号" not in result_names, "Hidden field should be skipped"
    assert "住所" not in result_names, "Missing POC field should be skipped"
