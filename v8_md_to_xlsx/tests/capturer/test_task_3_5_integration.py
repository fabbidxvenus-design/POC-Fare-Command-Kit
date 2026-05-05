"""Quick integration test for Task 3.5 - verify section_text is passed to find_section_bbox."""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from capturer.orchestrator import CaptureOrchestrator
from capturer.models import SectionCapturePlan


def test_collect_section_bboxes_passes_section_text():
    """Verify that _collect_section_bboxes passes section_text to browser_driver.find_section_bbox."""
    
    # Create mock browser driver
    mock_browser = MagicMock()
    mock_browser.find_section_bbox.return_value = {
        "x": 100,
        "y": 200,
        "width": 800,
        "height": 600
    }
    
    # Create orchestrator with mocked dependencies
    orchestrator = CaptureOrchestrator(
        server_manager=MagicMock(),
        browser_driver=mock_browser,
        reader=MagicMock(),
        annotator=MagicMock(),
        screen_map={}
    )
    
    # Create test section plans with section_text
    section_plans = [
        SectionCapturePlan(
            index=1,
            name="検索条件エリア",
            slug="s1-search",
            items=["item1", "item2"],
            scroll_selector=".ant-collapse",
            excel_order=1,
            section_text="検索条件エリア"  # This should be passed to find_section_bbox
        ),
        SectionCapturePlan(
            index=2,
            name="編集フォーム",
            slug="s2-form",
            items=["item3", "item4"],
            scroll_selector="form.ant-form",
            excel_order=2,
            section_text="編集フォーム"  # This should be passed to find_section_bbox
        )
    ]
    
    # Call _collect_section_bboxes
    bboxes = orchestrator._collect_section_bboxes(section_plans)
    
    # Verify find_section_bbox was called with section_text parameter
    assert mock_browser.find_section_bbox.call_count == 2
    
    # Check first call
    first_call = mock_browser.find_section_bbox.call_args_list[0]
    assert first_call[0][0] == ".ant-collapse"  # selector
    assert first_call[1]["section_name"] == "検索条件エリア"  # section_text passed as section_name
    
    # Check second call
    second_call = mock_browser.find_section_bbox.call_args_list[1]
    assert second_call[0][0] == "form.ant-form"  # selector
    assert second_call[1]["section_name"] == "編集フォーム"  # section_text passed as section_name
    
    # Verify bboxes were created correctly
    assert len(bboxes) == 2
    assert bboxes[0].section_name == "検索条件エリア"
    assert bboxes[0].x == 100
    assert bboxes[0].y == 200
    assert bboxes[1].section_name == "編集フォーム"
    
    print("✓ Test passed: section_text is correctly passed to find_section_bbox")


if __name__ == "__main__":
    test_collect_section_bboxes_passes_section_text()
    print("\nAll tests passed!")
