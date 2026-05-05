"""Unit tests for capturer/browser_driver.py (Playwright mocked).

Feature: auto-capture-screenshot
Validates: Requirements 4.6, 4.8
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch, PropertyMock

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from capturer.browser_driver import BrowserDriver


def _make_driver_with_mocks():
    """Return a BrowserDriver with mocked Playwright internals."""
    driver = BrowserDriver()
    mock_page = MagicMock()
    mock_browser = MagicMock()
    mock_playwright_ctx = MagicMock()
    mock_playwright_ctx.chromium.launch.return_value = mock_browser
    mock_browser.new_page.return_value = mock_page

    driver._playwright = mock_playwright_ctx
    driver._browser = mock_browser
    driver._page = mock_page
    return driver, mock_page, mock_browser


# ---------------------------------------------------------------------------
# navigate + screenshot sequence
# ---------------------------------------------------------------------------

def test_navigate_calls_goto_with_networkidle():
    driver, mock_page, _ = _make_driver_with_mocks()
    driver.navigate("http://localhost:5173/driver-master")
    mock_page.goto.assert_called_once_with(
        "http://localhost:5173/driver-master",
        wait_until="networkidle",
        timeout=BrowserDriver.NETWORK_IDLE_TIMEOUT,
    )


def test_screenshot_calls_page_screenshot(tmp_path):
    driver, mock_page, _ = _make_driver_with_mocks()
    out = tmp_path / "s0.png"
    driver.screenshot(out, full_page=True)
    mock_page.screenshot.assert_called_once_with(path=str(out), full_page=True)


# ---------------------------------------------------------------------------
# scroll_to — Requirements 4.6
# ---------------------------------------------------------------------------

def test_scroll_to_returns_true_when_element_found():
    driver, mock_page, _ = _make_driver_with_mocks()
    mock_element = MagicMock()
    mock_page.query_selector.return_value = mock_element
    assert driver.scroll_to(".search-panel") is True
    mock_element.scroll_into_view_if_needed.assert_called_once()


def test_scroll_to_returns_false_when_element_not_found():
    """Requirements 4.6: scroll_to returns False when element doesn't exist."""
    driver, mock_page, _ = _make_driver_with_mocks()
    mock_page.query_selector.return_value = None
    assert driver.scroll_to(".nonexistent") is False


def test_scroll_to_returns_false_on_exception():
    driver, mock_page, _ = _make_driver_with_mocks()
    mock_page.query_selector.side_effect = Exception("playwright error")
    assert driver.scroll_to(".search-panel") is False


# ---------------------------------------------------------------------------
# find_section_by_text — Requirements 2.2, 2.3, 2.4, 2.5
# ---------------------------------------------------------------------------

def test_find_section_by_text_returns_bbox_when_match_found():
    """Requirements 2.3, 2.4: fuzzy matching returns bbox when confidence >= threshold."""
    driver, mock_page, _ = _make_driver_with_mocks()
    # Mock DOM elements with text content
    mock_page.evaluate.return_value = [
        {"text": "検索条件エリア - Search Area", "bbox": {"x": 10, "y": 20, "width": 300, "height": 150}},
        {"text": "Other Section", "bbox": {"x": 50, "y": 100, "width": 200, "height": 100}},
    ]
    result = driver.find_section_by_text("検索条件エリア", confidence_threshold=0.7)
    assert result is not None
    assert result["x"] == 10
    assert result["y"] == 20


def test_find_section_by_text_returns_none_when_below_threshold():
    """Requirements 2.5: returns None when no match meets confidence threshold."""
    driver, mock_page, _ = _make_driver_with_mocks()
    mock_page.evaluate.return_value = [
        {"text": "Completely Different Text", "bbox": {"x": 10, "y": 20, "width": 300, "height": 150}},
    ]
    result = driver.find_section_by_text("検索条件エリア", confidence_threshold=0.7)
    assert result is None


def test_find_section_by_text_returns_none_when_no_elements():
    """Requirements 2.2: returns None when no section containers found."""
    driver, mock_page, _ = _make_driver_with_mocks()
    mock_page.evaluate.return_value = []
    result = driver.find_section_by_text("検索条件エリア")
    assert result is None


def test_find_section_by_text_returns_none_on_exception():
    """Requirements 2.5: returns None on error, allowing fallback to CSS selector."""
    driver, mock_page, _ = _make_driver_with_mocks()
    mock_page.evaluate.side_effect = Exception("js error")
    result = driver.find_section_by_text("検索条件エリア")
    assert result is None


def test_find_section_by_text_selects_best_match():
    """Requirements 2.3: selects element with highest similarity score."""
    driver, mock_page, _ = _make_driver_with_mocks()
    mock_page.evaluate.return_value = [
        {"text": "Search", "bbox": {"x": 10, "y": 20, "width": 100, "height": 50}},
        {"text": "検索条件エリア - Full Match", "bbox": {"x": 50, "y": 100, "width": 300, "height": 150}},
        {"text": "検索", "bbox": {"x": 200, "y": 300, "width": 150, "height": 80}},
    ]
    result = driver.find_section_by_text("検索条件エリア", confidence_threshold=0.5)
    assert result is not None
    # Should match the second element with "検索条件エリア - Full Match"
    assert result["x"] == 50
    assert result["y"] == 100


# ---------------------------------------------------------------------------
# find_section_bbox — Requirements 4.8
# ---------------------------------------------------------------------------

def test_find_section_bbox_returns_dict_when_found():
    driver, mock_page, _ = _make_driver_with_mocks()
    expected = {"x": 10, "y": 20, "width": 300, "height": 150}
    mock_page.evaluate.return_value = expected
    result = driver.find_section_bbox(".search-panel")
    assert result == expected


def test_find_section_bbox_returns_none_when_not_found():
    """Requirements 4.8: fallback returns None when selector doesn't match."""
    driver, mock_page, _ = _make_driver_with_mocks()
    mock_page.evaluate.return_value = None
    assert driver.find_section_bbox(".nonexistent") is None


def test_find_section_bbox_returns_none_on_exception():
    driver, mock_page, _ = _make_driver_with_mocks()
    mock_page.evaluate.side_effect = Exception("js error")
    assert driver.find_section_bbox(".search-panel") is None


def test_find_section_bbox_tries_fuzzy_match_first_when_section_name_provided():
    """Requirements 2.4, 2.5: tries fuzzy match first, falls back to CSS selector."""
    driver, mock_page, _ = _make_driver_with_mocks()
    
    # Mock fuzzy match to succeed
    fuzzy_bbox = {"x": 100, "y": 200, "width": 400, "height": 250}
    css_bbox = {"x": 10, "y": 20, "width": 300, "height": 150}
    
    # First call is for fuzzy matching (find_section_by_text)
    # Second call would be for CSS selector fallback (not reached in this test)
    mock_page.evaluate.side_effect = [
        [{"text": "検索条件エリア - Search Area", "bbox": fuzzy_bbox}],
    ]
    
    result = driver.find_section_bbox(".search-panel", section_name="検索条件エリア")
    
    # Should return fuzzy match result, not CSS selector result
    assert result == fuzzy_bbox


def test_find_section_bbox_falls_back_to_css_when_fuzzy_match_fails():
    """Requirements 2.5, 3.2: falls back to CSS selector when fuzzy match fails."""
    driver, mock_page, _ = _make_driver_with_mocks()
    
    # Mock fuzzy match to fail (no elements found)
    css_bbox = {"x": 10, "y": 20, "width": 300, "height": 150}
    
    # First call is for fuzzy matching (returns empty list)
    # Second call is for CSS selector fallback
    mock_page.evaluate.side_effect = [
        [],  # fuzzy match finds no elements
        css_bbox,  # CSS selector fallback succeeds
    ]
    
    result = driver.find_section_bbox(".search-panel", section_name="検索条件エリア")
    
    # Should return CSS selector result after fuzzy match fails
    assert result == css_bbox


def test_find_section_bbox_uses_css_only_when_no_section_name():
    """Requirements 3.2: uses CSS selector only when section_name not provided."""
    driver, mock_page, _ = _make_driver_with_mocks()
    
    css_bbox = {"x": 10, "y": 20, "width": 300, "height": 150}
    mock_page.evaluate.return_value = css_bbox
    
    result = driver.find_section_bbox(".search-panel")
    
    # Should return CSS selector result (no fuzzy matching attempted)
    assert result == css_bbox
    # Verify evaluate was called only once (for CSS selector, not fuzzy match)
    assert mock_page.evaluate.call_count == 1


# ---------------------------------------------------------------------------
# stop() releases resources
# ---------------------------------------------------------------------------

def test_stop_closes_browser_and_playwright():
    driver, _, mock_browser = _make_driver_with_mocks()
    mock_playwright_ctx = driver._playwright
    driver.stop()
    mock_browser.close.assert_called_once()
    mock_playwright_ctx.stop.assert_called_once()
    assert driver._browser is None
    assert driver._page is None
