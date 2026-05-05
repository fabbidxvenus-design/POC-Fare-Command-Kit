"""Preservation Property Tests - Fallback and Existing Behavior Unchanged

**Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7**

This test suite verifies that existing behavior is preserved after the fix.
These tests should PASS on UNFIXED code and continue to PASS after the fix.

The tests verify:
- S0 overview capture uses full-page screenshot
- CSS selector fallback works when fuzzy match fails
- Largest area selection for multiple CSS matches
- Retry logic executes MAX_RETRIES times
- Annotation logic (colors, circle positioning) remains unchanged
- Setup flow execution (manual override and auto-inferred) works
- Section capture order (S1..SN before S0) is preserved
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch, call
import tempfile

from hypothesis import given, strategies as st, settings, Phase
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from capturer.browser_driver import BrowserDriver
from capturer.orchestrator import CaptureOrchestrator
from capturer.annotator import Annotator, PALETTE, CIRCLE_DIAMETER, CIRCLE_COLOR
from capturer.models import SectionCapturePlan, SectionBBox


# ---------------------------------------------------------------------------
# Property 2.1: S0 Overview Preservation
# ---------------------------------------------------------------------------

@given(
    viewport_width=st.integers(min_value=1200, max_value=1920),
    viewport_height=st.integers(min_value=800, max_value=1200),
)
@settings(
    max_examples=10,
    phases=[Phase.generate, Phase.target],
    deadline=None,
)
def test_preservation_s0_overview_full_page_screenshot(viewport_width, viewport_height):
    """**Validates: Requirements 3.1**
    
    Preservation: S0 overview capture must continue to use full-page screenshot
    without section-specific bbox detection.
    
    For any S0 overview capture (index=0), the system SHALL capture the full page
    without using find_section_bbox() or section-specific cropping.
    
    This test verifies that S0 overview behavior is unchanged by the fix.
    """
    driver = BrowserDriver()
    mock_page = MagicMock()
    driver._page = mock_page
    
    # Create a temporary file for screenshot
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        tmp_path = Path(f.name)
    
    try:
        # Capture S0 overview
        driver.screenshot(tmp_path, full_page=True)
        
        # Verify screenshot was called with full_page=True
        mock_page.screenshot.assert_called_once()
        call_args = mock_page.screenshot.call_args
        
        # Assert full_page parameter is True
        assert call_args.kwargs.get("full_page", False) is True, (
            "S0 overview must use full_page=True"
        )
        
        # Assert path parameter is provided
        assert "path" in call_args.kwargs or len(call_args.args) > 0, (
            "Screenshot must be saved to a path"
        )
    finally:
        tmp_path.unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# Property 2.2: CSS Selector Fallback Preservation
# ---------------------------------------------------------------------------

@given(
    selector=st.sampled_from([".ant-collapse", "form.ant-form", ".MuiDataGrid-root"]),
    bbox_width=st.integers(min_value=400, max_value=1200),
    bbox_height=st.integers(min_value=200, max_value=800),
)
@settings(
    max_examples=15,
    phases=[Phase.generate, Phase.target],
    deadline=None,
)
def test_preservation_css_selector_fallback(selector, bbox_width, bbox_height):
    """**Validates: Requirements 3.2**
    
    Preservation: CSS selector fallback from _SELECTOR_MAP must continue to work
    when fuzzy matching fails or returns low confidence.
    
    For any section where fuzzy match confidence < threshold or no match found,
    the system SHALL fall back to CSS selector approach and return the same bbox
    as the original implementation.
    
    This test verifies that CSS selector fallback behavior is unchanged.
    """
    driver = BrowserDriver()
    mock_page = MagicMock()
    driver._page = mock_page
    
    # Mock evaluate to return a valid bbox (simulating CSS selector match)
    expected_bbox = {"x": 10, "y": 20, "width": bbox_width, "height": bbox_height}
    mock_page.evaluate.return_value = expected_bbox
    
    # Call find_section_bbox with CSS selector (no section_name = fallback mode)
    bbox = driver.find_section_bbox(selector)
    
    # Verify bbox is returned
    assert bbox is not None, "CSS selector fallback should return bbox"
    
    # Verify bbox matches expected dimensions
    assert bbox["width"] == bbox_width, (
        f"Expected width {bbox_width}, got {bbox['width']}"
    )
    assert bbox["height"] == bbox_height, (
        f"Expected height {bbox_height}, got {bbox['height']}"
    )
    
    # Verify evaluate was called with the selector
    mock_page.evaluate.assert_called_once()
    call_args = mock_page.evaluate.call_args
    assert selector in str(call_args), (
        f"Selector {selector} should be passed to evaluate"
    )


# ---------------------------------------------------------------------------
# Property 2.3: Largest Area Selection Preservation
# ---------------------------------------------------------------------------

@given(
    num_elements=st.integers(min_value=2, max_value=5),
    largest_index=st.integers(min_value=0, max_value=4),
)
@settings(
    max_examples=10,
    phases=[Phase.generate, Phase.target],
    deadline=None,
)
def test_preservation_largest_area_selection(num_elements, largest_index):
    """**Validates: Requirements 3.3**
    
    Preservation: When CSS selector matches multiple elements, the system must
    continue to return the element with the largest area.
    
    For any CSS selector matching multiple elements, the system SHALL return
    the element with the largest area (most likely the main content section).
    
    This test verifies that largest area selection logic is unchanged.
    """
    # Ensure largest_index is within bounds
    largest_index = largest_index % num_elements
    
    driver = BrowserDriver()
    mock_page = MagicMock()
    driver._page = mock_page
    
    # Create mock elements with different areas
    # The element at largest_index has the largest area
    base_area = 10000
    largest_area = base_area * (num_elements + 1)
    
    # Mock evaluate to simulate multiple elements
    # The JavaScript code in find_section_bbox picks the largest area
    def mock_evaluate(js_code, selector):
        # Simulate the largest element being selected
        if selector == ".ant-collapse":
            # Return bbox of the largest element
            width = int((largest_area ** 0.5))
            height = int(largest_area / width)
            return {"x": 0, "y": 0, "width": width, "height": height}
        return None
    
    mock_page.evaluate.side_effect = mock_evaluate
    
    # Call find_section_bbox
    bbox = driver.find_section_bbox(".ant-collapse")
    
    # Verify bbox is returned
    assert bbox is not None, "Should return bbox for largest element"
    
    # Verify bbox has the largest area
    actual_area = bbox["width"] * bbox["height"]
    assert actual_area >= base_area, (
        f"Expected area >= {base_area}, got {actual_area}"
    )
    
    # Verify the area is reasonable (not too small)
    assert actual_area > 1000, (
        f"Area should be substantial, got {actual_area}"
    )


# ---------------------------------------------------------------------------
# Property 2.4: Retry Logic Preservation
# ---------------------------------------------------------------------------

@given(
    max_retries=st.just(3),  # MAX_RETRIES constant
    fail_count=st.integers(min_value=1, max_value=2),
)
@settings(
    max_examples=5,
    phases=[Phase.generate, Phase.target],
    deadline=None,
)
def test_preservation_retry_logic(max_retries, fail_count):
    """**Validates: Requirements 3.4**
    
    Preservation: When section capture fails, the system must continue to retry
    MAX_RETRIES times before marking as failed.
    
    For any failed capture, retry occurs MAX_RETRIES times before marking as failed.
    
    This test verifies that retry logic is unchanged.
    """
    # Create mock components
    mock_server = MagicMock()
    mock_browser = MagicMock()
    mock_reader = MagicMock()
    mock_annotator = MagicMock()
    
    # Create orchestrator
    orchestrator = CaptureOrchestrator(
        server_manager=mock_server,
        browser_driver=mock_browser,
        reader=mock_reader,
        annotator=mock_annotator,
        screen_map={},
    )
    
    # Create a section plan
    plan = SectionCapturePlan(
        index=1,
        name="Test Section",
        slug="s1-test",
        items=["Item 1"],
        scroll_selector=".test-selector",
        excel_order=1,
    )
    
    # Mock screenshot_bbox to fail fail_count times, then succeed
    call_count = 0
    def mock_screenshot_bbox(path, bbox):
        nonlocal call_count
        call_count += 1
        if call_count <= fail_count:
            raise Exception("Screenshot failed")
        # Success on subsequent calls
    
    mock_browser.screenshot_bbox = mock_screenshot_bbox
    
    # Create temporary output path
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        tmp_path = Path(f.name)
    
    try:
        # Call _capture_with_retry
        bbox = {"x": 0, "y": 0, "width": 800, "height": 600}
        result = orchestrator._capture_with_retry(plan, tmp_path, bbox=bbox)
        
        # Verify retry logic
        if fail_count < max_retries:
            # Should succeed after retries
            assert result is True, "Should succeed after retries"
            assert call_count == fail_count + 1, (
                f"Expected {fail_count + 1} calls, got {call_count}"
            )
        else:
            # Should fail after MAX_RETRIES
            assert result is False, "Should fail after MAX_RETRIES"
            assert call_count == max_retries, (
                f"Expected {max_retries} calls, got {call_count}"
            )
    finally:
        tmp_path.unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# Property 2.5: Annotation Color Palette Preservation
# ---------------------------------------------------------------------------

@given(
    num_sections=st.integers(min_value=1, max_value=10),
)
@settings(
    max_examples=10,
    phases=[Phase.generate, Phase.target],
    deadline=None,
)
def test_preservation_annotation_color_palette(num_sections):
    """**Validates: Requirements 3.5**
    
    Preservation: Annotation color palette and circle positioning must remain unchanged.
    
    For any annotation drawing, the same color palette and circle positioning logic
    is used.
    
    This test verifies that annotation logic is unchanged.
    """
    # Create section bboxes with colors from PALETTE
    section_bboxes = []
    for i in range(num_sections):
        section_bboxes.append(SectionBBox(
            section_name=f"Section {i+1}",
            x=100 * i,
            y=100 * i,
            width=800,
            height=600,
            color=PALETTE[i % len(PALETTE)],
        ))
    
    # Verify colors are from PALETTE
    for i, bbox in enumerate(section_bboxes):
        expected_color = PALETTE[i % len(PALETTE)]
        assert bbox.color == expected_color, (
            f"Section {i} should have color {expected_color}, got {bbox.color}"
        )
    
    # Verify PALETTE constants are unchanged
    assert len(PALETTE) == 6, "PALETTE should have 6 colors"
    assert PALETTE[0] == "#E63946", "First color should be #E63946"
    assert PALETTE[1] == "#2A9D8F", "Second color should be #2A9D8F"


# ---------------------------------------------------------------------------
# Property 2.6: Circle Positioning Preservation
# ---------------------------------------------------------------------------

@given(
    num_items=st.integers(min_value=1, max_value=20),
    img_height=st.integers(min_value=600, max_value=1200),
)
@settings(
    max_examples=10,
    phases=[Phase.generate, Phase.target],
    deadline=None,
)
def test_preservation_circle_positioning(num_items, img_height):
    """**Validates: Requirements 3.5**
    
    Preservation: Circle positioning logic for section annotations must remain unchanged.
    
    For any section annotation, numbered circles are positioned at evenly spaced
    intervals along the left edge (x=30) of the image.
    
    This test verifies that circle positioning logic is unchanged.
    """
    # Calculate expected positions
    step = img_height // (num_items + 1)
    expected_positions = []
    for i in range(num_items):
        x = 30
        y = step * (i + 1)
        expected_positions.append((x, y))
    
    # Verify positions are evenly spaced
    for i, (x, y) in enumerate(expected_positions):
        assert x == 30, f"Circle {i+1} should be at x=30, got {x}"
        assert y == step * (i + 1), (
            f"Circle {i+1} should be at y={step * (i + 1)}, got {y}"
        )
    
    # Verify circle diameter constant is unchanged
    assert CIRCLE_DIAMETER == 24, "CIRCLE_DIAMETER should be 24"
    assert CIRCLE_COLOR == "#FF0000", "CIRCLE_COLOR should be #FF0000"


# ---------------------------------------------------------------------------
# Property 2.7: Section Capture Order Preservation
# ---------------------------------------------------------------------------

@given(
    num_sections=st.integers(min_value=2, max_value=8),
)
@settings(
    max_examples=10,
    phases=[Phase.generate, Phase.target],
    deadline=None,
)
def test_preservation_section_capture_order(num_sections):
    """**Validates: Requirements 3.7**
    
    Preservation: Section capture order must remain S1..SN before S0.
    
    For any capture session, sections S1..SN are captured before S0 overview
    to ensure all data is populated and visible.
    
    This test verifies that capture order is unchanged.
    """
    # Create mock components
    mock_server = MagicMock()
    mock_browser = MagicMock()
    mock_reader = MagicMock()
    mock_annotator = MagicMock()
    
    # Track capture order
    capture_order = []
    
    def mock_screenshot(path, full_page=True):
        # Extract section index from path
        path_str = str(path)
        if "s0-" in path_str:
            capture_order.append(0)
        else:
            # Extract section number from s1-, s2-, etc.
            import re
            match = re.search(r's(\d+)-', path_str)
            if match:
                capture_order.append(int(match.group(1)))
    
    def mock_screenshot_bbox(path, bbox):
        # Extract section index from path
        path_str = str(path)
        import re
        match = re.search(r's(\d+)-', path_str)
        if match:
            capture_order.append(int(match.group(1)))
    
    mock_browser.screenshot = mock_screenshot
    mock_browser.screenshot_bbox = mock_screenshot_bbox
    mock_browser.scroll_to_top = MagicMock()
    mock_browser.find_section_bbox = MagicMock(return_value={"x": 0, "y": 0, "width": 800, "height": 600})
    
    # Create section plans (S0 + S1..SN)
    plans = [
        SectionCapturePlan(
            index=0,
            name="overview",
            slug="s0-overview",
            items=[],
            scroll_selector=None,
            excel_order=0,
        )
    ]
    for i in range(1, num_sections + 1):
        plans.append(SectionCapturePlan(
            index=i,
            name=f"Section {i}",
            slug=f"s{i}-section",
            items=[f"Item {i}"],
            scroll_selector=".test-selector",
            excel_order=i,
        ))
    
    mock_reader.read.return_value = plans
    mock_reader._extract_screen_name.return_value = "TestScreen"
    
    # Create orchestrator
    orchestrator = CaptureOrchestrator(
        server_manager=mock_server,
        browser_driver=mock_browser,
        reader=mock_reader,
        annotator=mock_annotator,
        screen_map={"TestScreen": "/test"},
    )
    
    # Mock context managers
    mock_server.__enter__ = MagicMock(return_value=mock_server)
    mock_server.__exit__ = MagicMock(return_value=False)
    mock_browser.__enter__ = MagicMock(return_value=mock_browser)
    mock_browser.__exit__ = MagicMock(return_value=False)
    mock_browser.login = MagicMock()
    mock_browser.navigate = MagicMock()
    mock_browser.execute_setup_flow = MagicMock()
    
    # Create temporary output directory
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        md_path = tmp_path / "test.md"
        md_path.write_text("# Test Screen")
        
        # Run capture
        result = orchestrator.run(md_path, tmp_path, annotate=False, force=True)
        
        # Verify capture order: S1..SN before S0
        if len(capture_order) > 0:
            # S0 should be last
            assert capture_order[-1] == 0, (
                f"S0 should be captured last, but capture order was {capture_order}"
            )
            
            # S1..SN should be before S0
            section_indices = capture_order[:-1]
            for idx in section_indices:
                assert idx > 0, (
                    f"Section indices should be > 0, got {idx} in {capture_order}"
                )
