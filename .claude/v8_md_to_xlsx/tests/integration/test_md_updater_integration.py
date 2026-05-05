"""Integration tests for MD file updater.

Tests the complete workflow of updating MD files based on POC annotations.

**Validates: Requirements 2.1, 2.2, 2.3, 3.1, 3.2, 3.3**
"""

import pytest
from pathlib import Path
from v8_md_to_xlsx.updater.md_file_updater import MDFileUpdater, UpdateAction
from v8_md_to_xlsx.matcher.annotation_matcher import (
    AnnotationMatcher,
    MatchType,
)
from v8_md_to_xlsx.parser.md_annotation_parser import (
    MDAnnotation,
    MDAnnotationMetadata,
    parse_md_annotations,
)
from v8_md_to_xlsx.capturer.poc_annotation_extractor import (
    POCAnnotation,
    POCAnnotationMetadata,
)


@pytest.mark.integration
def test_full_update_workflow(tmp_path):
    """Test the complete workflow: parse MD → match → update → verify.
    
    This test demonstrates the full synchronization workflow:
    1. Create a test MD file with mismatched annotations
    2. Create POC annotation metadata (ground truth)
    3. Parse MD annotations
    4. Match POC and MD annotations
    5. Update MD file to match POC
    6. Verify the update was successful
    """
    # Create a test MD file with mismatched annotations
    md_content = """# Test Design Spec

## 表示項目

#### 1.4.1 検索条件エリア (Search Area)

This is the search area section.

| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 |
| --- | ------ | ------ | ---- | -------- | ------ | ---- |
| 1 | 業者 | textInput | String | 入力 | ○ | W:650 |
| 2 | 号車 | textInput | String | 入力 | - | W:250 |
| 3 | ドライバー | textInput | String | 入力 | - | W:330 |

Some text after the table.
"""
    
    md_file = tmp_path / "test_design.md"
    md_file.write_text(md_content, encoding="utf-8")
    
    # Create POC annotation metadata (ground truth)
    # POC says: 業者=1, 号車=3, ドライバー=2 (different from MD)
    poc_annotations = [
        POCAnnotation(number=1, element_name="業者", x=100, y=50),
        POCAnnotation(number=2, element_name="ドライバー", x=300, y=50),
        POCAnnotation(number=3, element_name="号車", x=200, y=50),
    ]
    
    poc_metadata = POCAnnotationMetadata(
        section_id="1.4.1",
        section_name="検索条件エリア",
        screenshot_path=Path("dummy.png"),
        annotations=poc_annotations
    )
    
    # Parse MD annotations
    md_metadata_list = parse_md_annotations(md_file)
    assert len(md_metadata_list) == 1
    
    md_metadata = md_metadata_list[0]
    assert md_metadata.section_id == "1.4.1"
    assert len(md_metadata.annotations) == 3
    
    # Match POC and MD annotations
    matcher = AnnotationMatcher()
    matching_result = matcher.match_annotations(poc_metadata, md_metadata)
    
    # Verify matching results
    assert matching_result.exact_matches == 1  # 業者 matches
    assert matching_result.mismatches == 2  # 号車 and ドライバー mismatch
    assert matching_result.missing_in_md == 0
    assert matching_result.extra_in_md == 0
    
    # Update MD file to match POC
    updater = MDFileUpdater(create_backups=True)
    result = updater.update_from_matching_result(md_file, matching_result, md_metadata)
    
    # Verify update was successful
    assert result.success is True
    assert result.backup_path is not None
    assert result.backup_path.exists()
    
    # Verify actions performed
    assert len(result.actions) > 0
    update_actions = [action for action, _ in result.actions if action == UpdateAction.UPDATE_NUMBER]
    assert len(update_actions) == 2  # 2 mismatches were updated
    
    # Read updated MD file
    updated_content = md_file.read_text(encoding="utf-8")
    
    # Verify annotations were updated correctly
    # 業者 should still be 1
    assert "| 1 | 業者 |" in updated_content
    
    # 号車 should now be 3 (was 2)
    assert "| 3 | 号車 |" in updated_content
    assert "| 2 | 号車 |" not in updated_content
    
    # ドライバー should now be 2 (was 3)
    assert "| 2 | ドライバー |" in updated_content
    assert "| 3 | ドライバー |" not in updated_content
    
    # Verify non-annotation content was preserved
    assert "# Test Design Spec" in updated_content
    assert "## 表示項目" in updated_content
    assert "#### 1.4.1 検索条件エリア (Search Area)" in updated_content
    assert "This is the search area section." in updated_content
    assert "Some text after the table." in updated_content
    
    # Verify table structure was preserved
    assert "| No. | 項目名 | 項目ID | 種別 | データ型 | 入出力 | 必須 |" in updated_content
    assert "| --- | ------ | ------ | ---- | -------- | ------ | ---- |" in updated_content


@pytest.mark.integration
def test_update_with_missing_annotation(tmp_path):
    """Test updating MD file when POC has additional annotations."""
    # Create a test MD file with fewer annotations than POC
    md_content = """# Test Design Spec

## 表示項目

#### 1.4.1 検索条件エリア (Search Area)

| No. | 項目名 | 項目ID | 種別 |
| --- | ------ | ------ | ---- |
| 1 | 業者 | textInput | String |
| 2 | 号車 | textInput | String |
"""
    
    md_file = tmp_path / "test_design.md"
    md_file.write_text(md_content, encoding="utf-8")
    
    # Create POC annotation metadata with 3 annotations (MD only has 2)
    poc_annotations = [
        POCAnnotation(number=1, element_name="業者", x=100, y=50),
        POCAnnotation(number=2, element_name="号車", x=200, y=50),
        POCAnnotation(number=3, element_name="ドライバー", x=300, y=50),
    ]
    
    poc_metadata = POCAnnotationMetadata(
        section_id="1.4.1",
        section_name="検索条件エリア",
        screenshot_path=Path("dummy.png"),
        annotations=poc_annotations
    )
    
    # Parse MD annotations
    md_metadata_list = parse_md_annotations(md_file)
    md_metadata = md_metadata_list[0]
    
    # Match and update
    matcher = AnnotationMatcher()
    matching_result = matcher.match_annotations(poc_metadata, md_metadata)
    
    assert matching_result.missing_in_md == 1  # ドライバー is missing
    
    updater = MDFileUpdater(create_backups=True)
    result = updater.update_from_matching_result(md_file, matching_result, md_metadata)
    
    assert result.success is True
    
    # Verify new row was added
    updated_content = md_file.read_text(encoding="utf-8")
    assert "| 3 | ドライバー |" in updated_content
    
    # Verify actions
    add_actions = [action for action, _ in result.actions if action == UpdateAction.ADD_ROW]
    assert len(add_actions) == 1


@pytest.mark.integration
def test_update_with_extra_annotation(tmp_path):
    """Test updating MD file when MD has extra annotations not in POC."""
    # Create a test MD file with more annotations than POC
    md_content = """# Test Design Spec

## 表示項目

#### 1.4.1 検索条件エリア (Search Area)

| No. | 項目名 | 項目ID | 種別 |
| --- | ------ | ------ | ---- |
| 1 | 業者 | textInput | String |
| 2 | 号車 | textInput | String |
| 3 | ドライバー | textInput | String |
"""
    
    md_file = tmp_path / "test_design.md"
    md_file.write_text(md_content, encoding="utf-8")
    
    # Create POC annotation metadata with only 2 annotations (MD has 3)
    poc_annotations = [
        POCAnnotation(number=1, element_name="業者", x=100, y=50),
        POCAnnotation(number=2, element_name="号車", x=200, y=50),
    ]
    
    poc_metadata = POCAnnotationMetadata(
        section_id="1.4.1",
        section_name="検索条件エリア",
        screenshot_path=Path("dummy.png"),
        annotations=poc_annotations
    )
    
    # Parse MD annotations
    md_metadata_list = parse_md_annotations(md_file)
    md_metadata = md_metadata_list[0]
    
    # Match and update
    matcher = AnnotationMatcher()
    matching_result = matcher.match_annotations(poc_metadata, md_metadata)
    
    assert matching_result.extra_in_md == 1  # ドライバー is extra
    
    updater = MDFileUpdater(create_backups=True)
    result = updater.update_from_matching_result(md_file, matching_result, md_metadata)
    
    assert result.success is True
    
    # Verify extra row was removed
    updated_content = md_file.read_text(encoding="utf-8")
    assert "| 3 | ドライバー |" not in updated_content
    
    # Verify other rows are still present
    assert "| 1 | 業者 |" in updated_content
    assert "| 2 | 号車 |" in updated_content
    
    # Verify actions
    remove_actions = [action for action, _ in result.actions if action == UpdateAction.REMOVE_ROW]
    assert len(remove_actions) == 1


@pytest.mark.integration
def test_preservation_of_non_annotation_content(tmp_path):
    """Test that non-annotation content is preserved during update.
    
    **Validates: Requirements 3.1, 3.2, 3.3**
    """
    # Create a test MD file with rich content
    md_content = """# Test Design Spec

## 改訂履歴

| 版数 | 日付 | 変更内容 |
| ---- | ---- | -------- |
| 1.0 | 2026-03-30 | 新規作成 |

## 表示項目

#### 1.4.1 検索条件エリア (Search Area)

This is an important description that should be preserved.

**Note**: This section contains critical information.

| No. | 項目名 | 項目ID | 種別 | データ型 |
| --- | ------ | ------ | ---- | -------- |
| 1 | 業者 | textInput | String | 入力 |
| 2 | 号車 | textInput | String | 入力 |

Additional notes after the table.

#### 1.4.2 一覧グリッド (Data Grid)

This section should remain completely unchanged.

| No. | 項目名 | 項目ID |
| --- | ------ | ------ |
| 1 | ドライバーCD | driverCd |
"""
    
    md_file = tmp_path / "test_design.md"
    md_file.write_text(md_content, encoding="utf-8")
    
    # Create POC annotation metadata with a mismatch
    poc_annotations = [
        POCAnnotation(number=1, element_name="業者", x=100, y=50),
        POCAnnotation(number=3, element_name="号車", x=200, y=50),  # Changed from 2 to 3
    ]
    
    poc_metadata = POCAnnotationMetadata(
        section_id="1.4.1",
        section_name="検索条件エリア",
        screenshot_path=Path("dummy.png"),
        annotations=poc_annotations
    )
    
    # Parse MD annotations
    md_metadata_list = parse_md_annotations(md_file)
    md_metadata = md_metadata_list[0]  # Get first section (1.4.1)
    
    # Match and update
    matcher = AnnotationMatcher()
    matching_result = matcher.match_annotations(poc_metadata, md_metadata)
    
    updater = MDFileUpdater(create_backups=True)
    result = updater.update_from_matching_result(md_file, matching_result, md_metadata)
    
    assert result.success is True
    
    # Read updated content
    updated_content = md_file.read_text(encoding="utf-8")
    
    # Verify all non-annotation content was preserved
    assert "# Test Design Spec" in updated_content
    assert "## 改訂履歴" in updated_content
    assert "| 1.0 | 2026-03-30 | 新規作成 |" in updated_content
    assert "This is an important description that should be preserved." in updated_content
    assert "**Note**: This section contains critical information." in updated_content
    assert "Additional notes after the table." in updated_content
    
    # Verify section 1.4.2 was completely unchanged
    assert "#### 1.4.2 一覧グリッド (Data Grid)" in updated_content
    assert "This section should remain completely unchanged." in updated_content
    assert "| 1 | ドライバーCD | driverCd |" in updated_content
    
    # Verify only the annotation number was changed in section 1.4.1
    assert "| 3 | 号車 |" in updated_content
    assert "| 2 | 号車 |" not in updated_content
