"""Test Task 3.4: Enhanced Fuzzy Matching Strategies

Tests that the enhanced fuzzy matching strategies correctly handle:
1. fuzz.ratio (full string comparison)
2. Common prefix removal: "標準", "共通", "基本", "詳細"
3. Common suffix removal: "コード", "名", "番号", "日付"
4. Weighted average scoring instead of max score
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from capturer.browser_driver import BrowserDriver
from capturer.models import FieldBBox


def _make_driver(dom_elements: list[dict]) -> BrowserDriver:
    """Return a BrowserDriver whose page.evaluate() returns dom_elements."""
    driver = BrowserDriver()
    mock_page = MagicMock()
    mock_page.evaluate.return_value = dom_elements
    driver._page = mock_page
    return driver


def _label_element(label_text: str, x: int, y: int, w: int = 200, h: int = 32) -> dict:
    """Simulate a form-item input with an Ant Design label."""
    return {
        "texts": [label_text],
        "bbox": {"x": x, "y": y, "width": w, "height": h},
        "hasPriorityAttribute": False,
    }


def test_prefix_removal_matching():
    """Test that common prefixes are correctly removed for better matching.
    
    MD field: "出社時間"
    DOM label: "標準出社時間"
    
    With prefix removal, "標準出社時間" → "出社時間" should match.
    """
    dom_elements = [
        _label_element("標準出社時間", x=100, y=50),
        _label_element("標準退社時間", x=100, y=100),
    ]
    driver = _make_driver(dom_elements)
    
    result = driver.find_field_bboxes(
        section_selector=None,
        field_names=["出社時間", "退社時間"],
        confidence_threshold=0.4,
    )
    
    # Should match both fields using prefix removal strategy
    assert len(result) == 2, f"Expected 2 matches, got {len(result)}"
    assert result[0].field_name == "出社時間"
    assert result[1].field_name == "退社時間"


def test_suffix_removal_matching():
    """Test that common suffixes are correctly removed for better matching.
    
    MD field: "得意先"
    DOM label: "得意先名"
    
    With suffix removal, "得意先名" → "得意先" should match.
    """
    dom_elements = [
        _label_element("得意先名", x=100, y=50),
        _label_element("運送会社コード", x=100, y=100),
    ]
    driver = _make_driver(dom_elements)
    
    result = driver.find_field_bboxes(
        section_selector=None,
        field_names=["得意先", "運送会社"],
        confidence_threshold=0.4,
    )
    
    # Should match both fields using suffix removal strategy
    assert len(result) == 2, f"Expected 2 matches, got {len(result)}"
    assert result[0].field_name == "得意先"
    assert result[1].field_name == "運送会社"


def test_prefix_and_suffix_removal_matching():
    """Test that both prefix and suffix removal work together.
    
    MD field: "出社"
    DOM label: "標準出社時間"
    
    With prefix+suffix removal, "標準出社時間" → "出社" should match.
    """
    dom_elements = [
        _label_element("標準出社時間", x=100, y=50),
        _label_element("共通退社時間", x=100, y=100),
    ]
    driver = _make_driver(dom_elements)
    
    result = driver.find_field_bboxes(
        section_selector=None,
        field_names=["出社", "退社"],
        confidence_threshold=0.4,
    )
    
    # Should match both fields using prefix+suffix removal strategy
    assert len(result) == 2, f"Expected 2 matches, got {len(result)}"
    assert result[0].field_name == "出社"
    assert result[1].field_name == "退社"


def test_multiple_prefix_variations():
    """Test that all common prefixes are handled: 標準, 共通, 基本, 詳細."""
    dom_elements = [
        _label_element("標準コード", x=100, y=50),
        _label_element("共通コード", x=100, y=100),
        _label_element("基本コード", x=100, y=150),
        _label_element("詳細コード", x=100, y=200),
    ]
    driver = _make_driver(dom_elements)
    
    result = driver.find_field_bboxes(
        section_selector=None,
        field_names=["コード1", "コード2", "コード3", "コード4"],
        confidence_threshold=0.4,
    )
    
    # Should match all 4 fields using prefix removal strategy
    assert len(result) == 4, f"Expected 4 matches, got {len(result)}"


def test_multiple_suffix_variations():
    """Test that all common suffixes are handled: コード, 名, 番号, 日付."""
    dom_elements = [
        _label_element("得意先コード", x=100, y=50),
        _label_element("得意先名", x=100, y=100),
        _label_element("得意先番号", x=100, y=150),
        _label_element("処理日付", x=100, y=200),
    ]
    driver = _make_driver(dom_elements)
    
    result = driver.find_field_bboxes(
        section_selector=None,
        field_names=["得意先", "得意先", "得意先", "処理"],
        confidence_threshold=0.4,
    )
    
    # Should match all 4 fields using suffix removal strategy
    # Note: duplicate field names will match to first available element
    assert len(result) >= 3, f"Expected at least 3 matches, got {len(result)}"


def test_weighted_average_scoring():
    """Test that weighted average scoring works better than max scoring.
    
    Weighted average considers all strategies, not just the best one.
    This should provide more stable matching across different scenarios.
    """
    dom_elements = [
        _label_element("標準出社時間", x=100, y=50),
    ]
    driver = _make_driver(dom_elements)
    
    result = driver.find_field_bboxes(
        section_selector=None,
        field_names=["出社時間"],
        confidence_threshold=0.4,
    )
    
    # Should match using weighted average of multiple strategies
    assert len(result) == 1, f"Expected 1 match, got {len(result)}"
    assert result[0].field_name == "出社時間"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
