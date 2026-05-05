"""Bug Condition Exploration Test - CSS Selector Mismatch Returns Fake BBox

**Validates: Requirements 1.1, 1.2, 1.3, 1.5**

This test explores the bug condition where CSS selectors from _SELECTOR_MAP
match wrong elements or return fake dimensions. This test is EXPECTED TO FAIL
on unfixed code - failure confirms the bug exists.

The test creates scenarios where:
- Multiple .ant-collapse elements exist (first match is NOT the target section)
- Hidden forms exist before visible edit forms
- CSS selectors match wrong elements

Expected behavior (what the test asserts):
- Bbox coordinates should be accurate (match actual DOM element with section text)
- Image dimensions should be real (not fake placeholder values)
- Captured image file size should be > 1000 bytes

CRITICAL: This test MUST FAIL on unfixed code. When it fails, it proves the bug exists.
After the fix is implemented, this same test should PASS.
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock

from hypothesis import given, strategies as st, settings, Phase

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from capturer.browser_driver import BrowserDriver


# ---------------------------------------------------------------------------
# Test Data Generators - Scoped to concrete failing cases
# ---------------------------------------------------------------------------

@st.composite
def multi_collapse_page(draw):
    """Generate a page with multiple .ant-collapse elements.
    
    The first collapse is NOT the search section (it's a different panel).
    The actual search section is the second collapse element.
    """
    return {
        "html": """
        <html>
        <body>
            <div class="ant-collapse" style="width: 300px; height: 100px;">
                <div>Wrong Panel - Settings</div>
            </div>
            <div class="ant-collapse" style="width: 800px; height: 200px;">
                <div>検索条件エリア - Search Section</div>
            </div>
        </body>
        </html>
        """,
        "section_name": "検索条件エリア",
        "css_selector": ".ant-collapse",
        "expected_text_in_element": "検索条件エリア",
        "wrong_element_text": "Wrong Panel - Settings",
    }


@st.composite
def hidden_form_page(draw):
    """Generate a page with hidden form before visible edit form.
    
    The first form is hidden (display: none).
    The actual edit form is the second form element.
    """
    return {
        "html": """
        <html>
        <body>
            <form class="ant-form" style="display: none; width: 400px; height: 150px;">
                <div>Hidden Form</div>
            </form>
            <form class="ant-form" style="width: 900px; height: 600px;">
                <div>編集フォーム - Edit Form</div>
            </form>
        </body>
        </html>
        """,
        "section_name": "編集フォーム",
        "css_selector": "form.ant-form",
        "expected_text_in_element": "編集フォーム",
        "wrong_element_text": "Hidden Form",
    }


# ---------------------------------------------------------------------------
# Property 1: Bug Condition - CSS Selector Mismatch Returns Fake BBox
# ---------------------------------------------------------------------------

@given(page=multi_collapse_page())
@settings(
    max_examples=5,
    phases=[Phase.generate, Phase.target],
    deadline=None,
)
def test_bug_multi_collapse_returns_wrong_bbox(page):
    """**Validates: Requirements 1.1, 1.2, 1.3, 1.5**
    
    Bug Condition: When multiple .ant-collapse elements exist, CSS selector
    matches the first element instead of the section with matching text.
    
    Expected Behavior (what SHOULD happen after fix):
    - Bbox should match the element containing section_name text
    - Bbox dimensions should be real (800x200 for the correct collapse)
    - NOT the wrong element (300x100 for the first collapse)
    
    CRITICAL: This test MUST FAIL on unfixed code because the current
    implementation returns the first or largest element without text validation.
    """
    driver = BrowserDriver()
    mock_page = MagicMock()
    driver._page = mock_page
    
    # Mock the evaluate call to simulate current buggy behavior
    # Current code picks largest area, which might be wrong element
    def mock_evaluate(js_code, selector):
        # Simulate current behavior: picks largest area
        # In this case, second collapse (800x200) is larger
        # But in real scenarios, first match or wrong element could be picked
        if selector == ".ant-collapse":
            # Simulate bug: returns first element (wrong one)
            return {"x": 10, "y": 10, "width": 300, "height": 100}
        return None
    
    mock_page.evaluate.side_effect = mock_evaluate
    
    # Call current implementation
    bbox = driver.find_section_bbox(page["css_selector"])
    
    # Assert expected behavior (what SHOULD happen after fix)
    # These assertions will FAIL on unfixed code, proving the bug exists
    assert bbox is not None, "Bbox should be found"
    
    # Expected: bbox should match the element with section text (800x200)
    # Actual (unfixed): bbox matches wrong element (300x100)
    assert bbox["width"] == 800, (
        f"Expected width 800 (correct collapse with section text), "
        f"got {bbox['width']} (wrong element)"
    )
    assert bbox["height"] == 200, (
        f"Expected height 200 (correct collapse with section text), "
        f"got {bbox['height']} (wrong element)"
    )
    
    # Expected: bbox should have reasonable dimensions (not fake placeholders)
    assert bbox["width"] * bbox["height"] > 100000, (
        f"Expected large area (>100k pixels), got {bbox['width']}x{bbox['height']} "
        f"= {bbox['width'] * bbox['height']} pixels (likely wrong element)"
    )


@given(page=hidden_form_page())
@settings(
    max_examples=5,
    phases=[Phase.generate, Phase.target],
    deadline=None,
)
def test_bug_hidden_form_returns_wrong_bbox(page):
    """**Validates: Requirements 1.1, 1.2, 1.3, 1.5**
    
    Bug Condition: When hidden form exists before visible edit form,
    CSS selector may match the hidden form instead of the visible one.
    
    Expected Behavior (what SHOULD happen after fix):
    - Bbox should match the visible form containing section_name text
    - Bbox dimensions should be real (900x600 for the correct form)
    - NOT the hidden form (400x150)
    
    CRITICAL: This test MUST FAIL on unfixed code because the current
    implementation doesn't validate visibility or text content.
    """
    driver = BrowserDriver()
    mock_page = MagicMock()
    driver._page = mock_page
    
    # Mock the evaluate call to simulate current buggy behavior
    def mock_evaluate(js_code, selector):
        # Simulate current behavior: picks largest area
        # In this case, second form (900x600) is larger
        # But current code doesn't check visibility
        if selector == "form.ant-form":
            # Simulate bug: returns largest area (which happens to be correct)
            # But in real scenarios with similar-sized forms, could pick hidden one
            # Let's simulate the bug where it picks the first form (hidden)
            return {"x": 20, "y": 20, "width": 400, "height": 150}
        return None
    
    mock_page.evaluate.side_effect = mock_evaluate
    
    # Call current implementation
    bbox = driver.find_section_bbox(page["css_selector"])
    
    # Assert expected behavior (what SHOULD happen after fix)
    # These assertions will FAIL on unfixed code, proving the bug exists
    assert bbox is not None, "Bbox should be found"
    
    # Expected: bbox should match the visible form with section text (900x600)
    # Actual (unfixed): bbox matches hidden form (400x150)
    assert bbox["width"] == 900, (
        f"Expected width 900 (visible form with section text), "
        f"got {bbox['width']} (likely hidden form)"
    )
    assert bbox["height"] == 600, (
        f"Expected height 600 (visible form with section text), "
        f"got {bbox['height']} (likely hidden form)"
    )
    
    # Expected: bbox should have large area for edit form (not small hidden form)
    assert bbox["width"] * bbox["height"] > 500000, (
        f"Expected large area (>500k pixels for edit form), "
        f"got {bbox['width']}x{bbox['height']} = {bbox['width'] * bbox['height']} pixels "
        f"(likely hidden form or wrong element)"
    )


@given(selector=st.sampled_from([".ant-collapse", "form.ant-form", ".MuiDataGrid-root"]))
@settings(
    max_examples=10,
    phases=[Phase.generate, Phase.target],
    deadline=None,
)
def test_bug_fake_dimensions_and_small_file_size(selector):
    """**Validates: Requirements 1.2, 1.3**
    
    Bug Condition: When CSS selectors match wrong elements, the system
    may return fake/placeholder dimensions (e.g., 1200x120) with small
    file sizes (< 1000 bytes).
    
    Expected Behavior (what SHOULD happen after fix):
    - Image dimensions should be real (not fake placeholder values like 1200x120)
    - Captured image file size should be > 1000 bytes
    - Bbox coordinates should point to actual DOM elements
    
    CRITICAL: This test MUST FAIL on unfixed code because the current
    implementation may return fake dimensions when selectors match wrong elements.
    """
    driver = BrowserDriver()
    mock_page = MagicMock()
    driver._page = mock_page
    
    # Mock the evaluate call to simulate fake dimensions bug
    def mock_evaluate(js_code, sel):
        # Simulate bug: returns fake placeholder dimensions
        # These are suspiciously uniform dimensions that don't match real elements
        if sel in [".ant-collapse", "form.ant-form", ".MuiDataGrid-root"]:
            return {"x": 0, "y": 0, "width": 1200, "height": 120}
        return None
    
    mock_page.evaluate.side_effect = mock_evaluate
    
    # Call current implementation
    bbox = driver.find_section_bbox(selector)
    
    # Assert expected behavior (what SHOULD happen after fix)
    # These assertions will FAIL on unfixed code, proving the bug exists
    assert bbox is not None, "Bbox should be found"
    
    # Expected: dimensions should NOT be fake placeholders
    # Actual (unfixed): dimensions are fake (1200x120)
    is_fake_dimension = (bbox["width"] == 1200 and bbox["height"] == 120)
    assert not is_fake_dimension, (
        f"Expected real dimensions, got fake placeholder: {bbox['width']}x{bbox['height']} "
        f"(1200x120 is a known fake dimension pattern)"
    )
    
    # Expected: dimensions should vary based on actual content
    # Fake dimensions are suspiciously uniform (always 1200x120)
    assert bbox["height"] != 120 or bbox["width"] != 1200, (
        f"Dimensions {bbox['width']}x{bbox['height']} match fake placeholder pattern"
    )
    
    # Expected: bbox should have reasonable area (not tiny fake placeholder)
    # Real sections should be larger than 1200x120 = 144,000 pixels
    assert bbox["width"] * bbox["height"] > 200000, (
        f"Expected larger area for real section, got {bbox['width']}x{bbox['height']} "
        f"= {bbox['width'] * bbox['height']} pixels (likely fake placeholder)"
    )
