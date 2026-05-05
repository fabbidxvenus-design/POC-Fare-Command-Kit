"""Unit tests for MD file updater.

Tests the MD file update logic that synchronizes MD annotations with POC annotations.

**Validates: Requirements 2.1, 2.2, 2.3, 3.1, 3.2, 3.3**
"""

import pytest
from pathlib import Path
from v8_md_to_xlsx.updater.md_file_updater import (
    MDFileUpdater,
    UpdateAction,
    UpdateResult,
    create_backup,
)
from v8_md_to_xlsx.matcher.annotation_matcher import (
    MatchingResult,
    AnnotationMatch,
    MatchType,
)
from v8_md_to_xlsx.parser.md_annotation_parser import (
    MDAnnotation,
    MDAnnotationMetadata,
)
from v8_md_to_xlsx.capturer.poc_annotation_extractor import POCAnnotation


@pytest.mark.unit
class TestMDFileUpdater:
    """Test MD file updater functionality."""
    
    def test_parse_table_row(self):
        """Test parsing a markdown table row into cells."""
        updater = MDFileUpdater()
        
        # Test standard table row
        row = "| 1 | 業者 | textInput | String | 入力 | ○ |"
        cells = updater._parse_table_row(row)
        
        assert len(cells) == 6
        assert cells[0] == "1"
        assert cells[1] == "業者"
        assert cells[2] == "textInput"
    
    def test_extract_annotation_number(self):
        """Test extracting annotation number from a table row."""
        updater = MDFileUpdater()
        
        row = "| 1 | 業者 | textInput | String | 入力 | ○ |"
        no_col_idx = 0
        
        number = updater._extract_annotation_number(row, no_col_idx)
        assert number == 1
    
    def test_update_row_annotation_number(self):
        """Test updating annotation number in a table row."""
        updater = MDFileUpdater()
        
        row = "| 1 | 業者 | textInput | String | 入力 | ○ |"
        no_col_idx = 0
        
        updated_row = updater._update_row_annotation_number(row, 5, no_col_idx)
        
        assert "| 5 |" in updated_row
        assert "| 業者 |" in updated_row
    
    def test_create_new_row(self):
        """Test creating a new table row for missing annotation."""
        updater = MDFileUpdater()
        
        headers = ["No.", "項目名", "項目ID", "種別", "データ型", "入出力"]
        annotation_number = 3
        element_name = "新規項目"
        no_col_idx = 0
        
        new_row = updater._create_new_row(headers, annotation_number, element_name, no_col_idx)
        
        assert "| 3 |" in new_row
        assert "| 新規項目 |" in new_row
    
    def test_find_row_by_annotation_number(self):
        """Test finding a table row by annotation number."""
        updater = MDFileUpdater()
        
        data_lines = [
            "| 1 | 業者 | textInput | String | 入力 | ○ |",
            "| 2 | 号車 | textInput | String | 入力 | - |",
            "| 3 | ドライバー | textInput | String | 入力 | - |",
        ]
        no_col_idx = 0
        
        row = updater._find_row_by_annotation_number(data_lines, 2, no_col_idx)
        
        assert row is not None
        assert "| 2 |" in row
        assert "| 号車 |" in row
    
    def test_update_table_with_mismatch(self):
        """Test updating a table with mismatched annotation numbers."""
        updater = MDFileUpdater()
        
        table_lines = [
            "| No. | 項目名 | 項目ID | 種別 |",
            "| --- | ------ | ------ | ---- |",
            "| 1 | 業者 | textInput | String |",
            "| 2 | 号車 | textInput | String |",
        ]
        
        # Create matching result with a mismatch
        poc_ann1 = POCAnnotation(number=1, element_name="業者", x=100, y=50)
        md_ann1 = MDAnnotation(number=1, element_name="業者", section="検索条件エリア")
        
        poc_ann2 = POCAnnotation(number=3, element_name="号車", x=200, y=50)
        md_ann2 = MDAnnotation(number=2, element_name="号車", section="検索条件エリア")
        
        matches = [
            AnnotationMatch(
                match_type=MatchType.EXACT,
                poc_annotation=poc_ann1,
                md_annotation=md_ann1,
                confidence=1.0
            ),
            AnnotationMatch(
                match_type=MatchType.MISMATCH,
                poc_annotation=poc_ann2,
                md_annotation=md_ann2,
                confidence=0.95
            ),
        ]
        
        matching_result = MatchingResult(
            section_id="1.4.1",
            matches=matches,
            exact_matches=1,
            mismatches=1,
            missing_in_md=0,
            extra_in_md=0,
            ambiguous_matches=0,
            is_synchronized=False
        )
        
        updated_lines, actions = updater._update_table(table_lines, matching_result)
        
        # Check that annotation 2 was updated to 3
        assert any("| 3 |" in line and "| 号車 |" in line for line in updated_lines)
        
        # Check actions
        assert len(actions) == 2
        assert any(action[0] == UpdateAction.UPDATE_NUMBER for action in actions)
    
    def test_update_table_with_missing_annotation(self):
        """Test updating a table with missing annotation."""
        updater = MDFileUpdater()
        
        table_lines = [
            "| No. | 項目名 | 項目ID | 種別 |",
            "| --- | ------ | ------ | ---- |",
            "| 1 | 業者 | textInput | String |",
        ]
        
        # Create matching result with a missing annotation
        poc_ann1 = POCAnnotation(number=1, element_name="業者", x=100, y=50)
        md_ann1 = MDAnnotation(number=1, element_name="業者", section="検索条件エリア")
        
        poc_ann2 = POCAnnotation(number=2, element_name="号車", x=200, y=50)
        
        matches = [
            AnnotationMatch(
                match_type=MatchType.EXACT,
                poc_annotation=poc_ann1,
                md_annotation=md_ann1,
                confidence=1.0
            ),
            AnnotationMatch(
                match_type=MatchType.MISSING_IN_MD,
                poc_annotation=poc_ann2,
                md_annotation=None,
                confidence=1.0
            ),
        ]
        
        matching_result = MatchingResult(
            section_id="1.4.1",
            matches=matches,
            exact_matches=1,
            mismatches=0,
            missing_in_md=1,
            extra_in_md=0,
            ambiguous_matches=0,
            is_synchronized=False
        )
        
        updated_lines, actions = updater._update_table(table_lines, matching_result)
        
        # Check that new row was added
        assert len(updated_lines) == 4  # header + separator + 2 data rows
        assert any("| 2 |" in line and "| 号車 |" in line for line in updated_lines)
        
        # Check actions
        assert any(action[0] == UpdateAction.ADD_ROW for action in actions)
    
    def test_update_table_with_extra_annotation(self):
        """Test updating a table with extra annotation."""
        updater = MDFileUpdater()
        
        table_lines = [
            "| No. | 項目名 | 項目ID | 種別 |",
            "| --- | ------ | ------ | ---- |",
            "| 1 | 業者 | textInput | String |",
            "| 2 | 号車 | textInput | String |",
        ]
        
        # Create matching result with an extra annotation
        poc_ann1 = POCAnnotation(number=1, element_name="業者", x=100, y=50)
        md_ann1 = MDAnnotation(number=1, element_name="業者", section="検索条件エリア")
        
        md_ann2 = MDAnnotation(number=2, element_name="号車", section="検索条件エリア")
        
        matches = [
            AnnotationMatch(
                match_type=MatchType.EXACT,
                poc_annotation=poc_ann1,
                md_annotation=md_ann1,
                confidence=1.0
            ),
            AnnotationMatch(
                match_type=MatchType.EXTRA_IN_MD,
                poc_annotation=None,
                md_annotation=md_ann2,
                confidence=1.0
            ),
        ]
        
        matching_result = MatchingResult(
            section_id="1.4.1",
            matches=matches,
            exact_matches=1,
            mismatches=0,
            missing_in_md=0,
            extra_in_md=1,
            ambiguous_matches=0,
            is_synchronized=False
        )
        
        updated_lines, actions = updater._update_table(table_lines, matching_result)
        
        # Check that extra row was removed
        assert len(updated_lines) == 3  # header + separator + 1 data row
        assert not any("| 2 |" in line and "| 号車 |" in line for line in updated_lines)
        
        # Check actions
        assert any(action[0] == UpdateAction.REMOVE_ROW for action in actions)


@pytest.mark.unit
def test_create_backup(tmp_path):
    """Test creating a backup file."""
    # Create a test MD file
    md_file = tmp_path / "test.md"
    md_file.write_text("# Test MD File\n\nSome content here.")
    
    # Create backup
    backup_path = create_backup(md_file)
    
    # Check that backup was created
    assert backup_path.exists()
    assert backup_path.name.startswith("test.backup_")
    assert backup_path.suffix == ".md"
    
    # Check that backup content matches original
    assert backup_path.read_text() == md_file.read_text()


@pytest.mark.unit
def test_update_from_matching_result_file_not_found(tmp_path):
    """Test update when MD file does not exist."""
    updater = MDFileUpdater()
    
    md_file = tmp_path / "nonexistent.md"
    
    matching_result = MatchingResult(
        section_id="1.4.1",
        matches=[],
        exact_matches=0,
        mismatches=0,
        missing_in_md=0,
        extra_in_md=0,
        ambiguous_matches=0,
        is_synchronized=True
    )
    
    md_metadata = MDAnnotationMetadata(
        section_id="1.4.1",
        section_name="検索条件エリア",
        annotations=[]
    )
    
    result = updater.update_from_matching_result(md_file, matching_result, md_metadata)
    
    assert result.success is False
    assert "not found" in result.error_message.lower()


@pytest.mark.unit
def test_find_table_range():
    """Test finding table range within a section."""
    updater = MDFileUpdater()
    
    lines = [
        "#### 1.4.1 検索条件エリア",
        "",
        "Some description text.",
        "",
        "| No. | 項目名 | 項目ID |",
        "| --- | ------ | ------ |",
        "| 1 | 業者 | textInput |",
        "| 2 | 号車 | textInput |",
        "",
        "More text after table.",
    ]
    
    start_idx = 1
    end_idx = len(lines)
    
    table_start, table_end = updater._find_table_range(lines, start_idx, end_idx)
    
    assert table_start == 4
    assert table_end == 8
