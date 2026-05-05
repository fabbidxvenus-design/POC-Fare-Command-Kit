"""Unit tests for section_text field extraction in SectionCapturePlan."""

import sys
from pathlib import Path

# Add parent directory to sys.path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import pytest
from capturer.md_section_reader import MDSectionReader


def test_section_text_extraction_removes_numbering():
    """Test that section_text field correctly removes numbering prefix from section names."""
    reader = MDSectionReader()
    
    # Test the helper method directly
    assert reader._extract_section_text("1.4.1 検索条件エリア") == "検索条件エリア"
    assert reader._extract_section_text("1.4.2 一覧") == "一覧"
    assert reader._extract_section_text("1.4.3 編集フォーム") == "編集フォーム"
    assert reader._extract_section_text("検索条件エリア") == "検索条件エリア"  # No numbering
    assert reader._extract_section_text("2.1.3.4 複雑な番号") == "複雑な番号"


def test_section_text_field_populated_in_plans(tmp_path):
    """Test that section_text field is populated correctly in SectionCapturePlan instances."""
    # Create a minimal MD file with sections
    md_content = """# Test Screen

## 1.4 表示項目

#### 1.4.1 検索条件エリア

| 項目名 | 型 |
|--------|-----|
| 検索キー | text |

#### 1.4.2 一覧

| 項目名 | 型 |
|--------|-----|
| ID | number |
"""
    
    md_file = tmp_path / "test_screen.md"
    md_file.write_text(md_content, encoding="utf-8")
    
    reader = MDSectionReader()
    plans = reader.read(md_file)
    
    # S0 overview should have section_text=None
    assert plans[0].index == 0
    assert plans[0].name == "overview"
    assert plans[0].section_text is None
    
    # S1 should have clean section text
    assert plans[1].index == 1
    assert plans[1].name == "1.4.1 検索条件エリア"
    assert plans[1].section_text == "検索条件エリア"
    
    # S2 should have clean section text
    assert plans[2].index == 2
    assert plans[2].name == "1.4.2 一覧"
    assert plans[2].section_text == "一覧"
