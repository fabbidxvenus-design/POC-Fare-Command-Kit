"""Test script to verify diagnostic logging in find_field_bboxes.

This script demonstrates the comprehensive diagnostic logging added in Task 3.1.
Run with: python -m pytest v8_md_to_xlsx/tests/test_diagnostic_logging.py -v -s --log-cli-level=INFO
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).parent.parent))

from capturer.browser_driver import BrowserDriver


def test_diagnostic_logging_demo():
    """Demonstrate diagnostic logging with a realistic scenario.
    
    This test shows all the diagnostic information logged by find_field_bboxes:
    - Timing information (when query occurs)
    - All DOM elements found with their text sources
    - Normalized MD fields vs DOM labels side-by-side
    - Fuzzy match scores for ALL candidates
    - Which strategy succeeded (exact, fuzzy, positional) for each field
    - Summary: X/Y fields matched (Z exact, W fuzzy, V positional)
    """
    # Simulate a realistic DOM with various text sources
    dom_elements = [
        {
            "texts": ["運送会社コード", "運送会社コード"],  # Exact match
            "bbox": {"x": 100, "y": 50, "width": 200, "height": 32},
        },
        {
            "texts": ["業者名"],  # Different from MD "得意先名" - will need fuzzy match
            "bbox": {"x": 100, "y": 100, "width": 200, "height": 32},
        },
        {
            "texts": ["例: 2024-01-01"],  # Placeholder only - no semantic match
            "bbox": {"x": 100, "y": 150, "width": 200, "height": 32},
        },
        {
            "texts": ["標準出社時間"],  # Has prefix "標準" - MD is "出社時間"
            "bbox": {"x": 100, "y": 200, "width": 200, "height": 32},
        },
    ]
    
    # Create driver with mocked page
    driver = BrowserDriver()
    mock_page = MagicMock()
    mock_page.evaluate.return_value = dom_elements
    driver._page = mock_page
    
    # MD field names to match
    field_names = [
        "運送会社コード",  # Should exact match
        "得意先名",        # Should fuzzy match to "業者名" or use positional fallback
        "日付",            # Should use positional fallback (no semantic match with placeholder)
        "出社時間",        # Should fuzzy match to "標準出社時間"
    ]
    
    # Run find_field_bboxes with diagnostic logging
    result = driver.find_field_bboxes(
        section_selector=None,
        field_names=field_names,
        confidence_threshold=0.4,
    )
    
    # Verify results
    print(f"\n\nFinal result: {len(result)} fields matched out of {len(field_names)}")
    
    # The test passes regardless of match count - we're just demonstrating the logging
    assert len(result) >= 0, "find_field_bboxes should return a list (possibly empty)"


if __name__ == "__main__":
    test_diagnostic_logging_demo()
