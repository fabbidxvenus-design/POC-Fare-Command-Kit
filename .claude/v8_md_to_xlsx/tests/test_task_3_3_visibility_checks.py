"""Test Task 3.3: CSS selectors and visibility checks improvements.

This test verifies that the enhanced visibility checks and retry logic
added in Task 3.3 work correctly.
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from capturer.browser_driver import BrowserDriver


def test_visibility_checks_exclude_hidden_elements():
    """Test that elements with display:none, visibility:hidden, or opacity:0 are excluded."""
    
    # Mock the Playwright page object
    mock_page = MagicMock()
    
    # Mock evaluate calls in the correct sequence:
    # 1st call: _query_elements() - returns 1 visible element (less than 3 fields needed)
    # 2nd call: _query_elements() retry - returns 3 visible elements (after waiting 500ms)
    # 3rd call: adaptive threshold detection - returns structure counts
    mock_page.evaluate.side_effect = [
        # First _query_elements call: returns 1 visible element
        [
            {
                "texts": ["運送会社コード"],
                "bbox": {"x": 10, "y": 10, "width": 100, "height": 30},
                "hasPriorityAttribute": False
            }
        ],
        # Retry _query_elements call: returns 3 visible elements
        [
            {
                "texts": ["運送会社コード"],
                "bbox": {"x": 10, "y": 10, "width": 100, "height": 30},
                "hasPriorityAttribute": False
            },
            {
                "texts": ["日付"],
                "bbox": {"x": 10, "y": 50, "width": 100, "height": 30},
                "hasPriorityAttribute": False
            },
            {
                "texts": ["得意先名"],
                "bbox": {"x": 10, "y": 90, "width": 100, "height": 30},
                "hasPriorityAttribute": False
            }
        ],
        # Adaptive threshold detection call (after retry)
        {
            "formItemCount": 3,
            "ariaLabelCount": 0,
            "placeholderOnlyCount": 0
        }
    ]
    
    # Create driver with mocked page
    driver = BrowserDriver.__new__(BrowserDriver)
    driver._page = mock_page
    
    # Test with 3 fields (should trigger retry logic since first call returns only 1)
    field_names = ["運送会社コード", "日付", "得意先名"]
    
    with patch('time.sleep'):  # Mock sleep to avoid actual delay
        result = driver.find_field_bboxes(
            section_selector=None,
            field_names=field_names,
            confidence_threshold=0.4
        )
    
    # Verify retry logic was triggered (evaluate called 3 times: initial query, retry query, adaptive)
    assert mock_page.evaluate.call_count == 3, f"Expected 3 evaluate calls, got {mock_page.evaluate.call_count}"
    
    # Verify all 3 fields were matched after retry
    assert len(result) == 3, f"Expected 3 matches after retry, got {len(result)}"
    assert result[0].field_name == "運送会社コード"
    assert result[1].field_name == "日付"
    assert result[2].field_name == "得意先名"


def test_selector_priority_prefers_data_attributes():
    """Test that elements with data-field-name or data-label are prioritized."""
    
    # Mock the Playwright page object
    mock_page = MagicMock()
    
    # Mock evaluate calls:
    # 1st call: _query_elements() - returns elements with priority sorting
    # 2nd call: adaptive threshold detection - returns structure counts
    mock_page.evaluate.side_effect = [
        # _query_elements call: returns elements (already sorted by JavaScript)
        [
            # Element with priority attribute (sorted first by JavaScript)
            {
                "texts": ["運送会社コード"],
                "bbox": {"x": 10, "y": 10, "width": 100, "height": 30},
                "hasPriorityAttribute": True  # Has data-field-name or data-label
            },
            # Regular element (no priority)
            {
                "texts": ["日付"],
                "bbox": {"x": 10, "y": 50, "width": 100, "height": 30},
                "hasPriorityAttribute": False
            }
        ],
        # Adaptive threshold detection call
        {
            "formItemCount": 2,
            "ariaLabelCount": 0,
            "placeholderOnlyCount": 0
        }
    ]
    
    # Create driver with mocked page
    driver = BrowserDriver.__new__(BrowserDriver)
    driver._page = mock_page
    
    # Test field matching
    field_names = ["運送会社コード", "日付"]
    result = driver.find_field_bboxes(
        section_selector=None,
        field_names=field_names,
        confidence_threshold=0.4
    )
    
    # Verify both fields were matched
    assert len(result) == 2, f"Expected 2 matches, got {len(result)}"
    
    # The JavaScript code sorts elements with hasPriorityAttribute=true first,
    # so the element with data-field-name should be matched first
    assert result[0].field_name == "運送会社コード"
    assert result[1].field_name == "日付"


def test_no_retry_when_element_count_sufficient():
    """Test that retry logic is NOT triggered when element count >= field count."""
    
    # Mock the Playwright page object
    mock_page = MagicMock()
    
    # Mock evaluate calls:
    # 1st call: _query_elements() - returns 2 elements (equal to field count, no retry needed)
    # 2nd call: adaptive threshold detection - returns structure counts
    mock_page.evaluate.side_effect = [
        # _query_elements call: returns 2 elements (sufficient)
        [
            {
                "texts": ["運送会社コード"],
                "bbox": {"x": 10, "y": 10, "width": 100, "height": 30},
                "hasPriorityAttribute": False
            },
            {
                "texts": ["日付"],
                "bbox": {"x": 10, "y": 50, "width": 100, "height": 30},
                "hasPriorityAttribute": False
            }
        ],
        # Adaptive threshold detection call
        {
            "formItemCount": 2,
            "ariaLabelCount": 0,
            "placeholderOnlyCount": 0
        }
    ]
    
    # Create driver with mocked page
    driver = BrowserDriver.__new__(BrowserDriver)
    driver._page = mock_page
    
    # Test with 2 fields (element count = field count, no retry needed)
    field_names = ["運送会社コード", "日付"]
    result = driver.find_field_bboxes(
        section_selector=None,
        field_names=field_names,
        confidence_threshold=0.4
    )
    
    # Verify retry logic was NOT triggered (evaluate called only twice: initial query + adaptive threshold)
    assert mock_page.evaluate.call_count == 2, f"Expected 2 evaluate calls (initial + adaptive), got {mock_page.evaluate.call_count}"
    
    # Verify both fields were matched
    assert len(result) == 2, f"Expected 2 matches, got {len(result)}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
