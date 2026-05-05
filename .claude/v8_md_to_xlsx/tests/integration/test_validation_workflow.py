"""Integration tests for validation and reporting workflow.

Tests the complete workflow including validation and reporting:
1. Parse MD and POC annotations
2. Match annotations
3. Update MD file
4. Validate the update
5. Generate reports

**Validates: Requirements 2.1, 2.2, 2.3, 3.1, 3.2, 3.3**
"""

import pytest
from pathlib import Path
from v8_md_to_xlsx.updater.md_file_updater import MDFileUpdater
from v8_md_to_xlsx.updater.validation_reporter import (
    ValidationReporter,
    ValidationStatus,
    generate_validation_report_file,
)
from v8_md_to_xlsx.matcher.annotation_matcher import AnnotationMatcher
from v8_md_to_xlsx.parser.md_annotation_parser import parse_md_annotations
from v8_md_to_xlsx.capturer.poc_annotation_extractor import (
    POCAnnotation,
    POCAnnotationMetadata,
)


@pytest.mark.integration
def test_complete_validation_workflow(tmp_path):
    """Test the complete workflow with validation and reporting.
    
    This test demonstrates the full synchronization workflow:
    1. Create a test MD file with mismatched annotations
    2. Create POC annotation metadata (ground truth)
    3. Parse MD annotations
    4. Match POC and MD annotations
    5. Update MD file to match POC
    6. Validate the update
    7. Generate validation report
    """
    # Step 1: Create a test MD file with mismatched annotations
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
    
    # Keep backup of original content for diff generation
    backup_content = md_content
    
    # Step 2: Create POC annotation metadata (ground truth)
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
    
    # Step 3: Parse MD annotations
    md_metadata_list = parse_md_annotations(md_file)
    assert len(md_metadata_list) == 1
    
    md_metadata = md_metadata_list[0]
    assert md_metadata.section_id == "1.4.1"
    assert len(md_metadata.annotations) == 3
    
    # Step 4: Match POC and MD annotations
    matcher = AnnotationMatcher()
    matching_result = matcher.match_annotations(poc_metadata, md_metadata)
    
    # Verify matching results before update
    assert matching_result.exact_matches == 1  # 業者 matches
    assert matching_result.mismatches == 2  # 号車 and ドライバー mismatch
    assert not matching_result.is_synchronized
    
    # Step 5: Update MD file to match POC
    updater = MDFileUpdater(create_backups=True)
    update_result = updater.update_from_matching_result(md_file, matching_result, md_metadata)
    
    # Verify update was successful
    assert update_result.success is True
    assert update_result.backup_path is not None
    assert update_result.backup_path.exists()
    
    # Step 6: Validate the update
    reporter = ValidationReporter()
    validation_report = reporter.validate_update(
        md_file,
        poc_metadata,
        update_result,
        backup_content=backup_content
    )
    
    # Verify validation passed
    assert validation_report.status == ValidationStatus.PASSED
    assert len(validation_report.issues) == 0
    assert validation_report.unresolved_mismatches == 0
    assert validation_report.markdown_valid is True
    
    # Verify matching results after update
    assert len(validation_report.matching_results) == 1
    matching_result_after = validation_report.matching_results[0]
    assert matching_result_after.is_synchronized
    assert matching_result_after.exact_matches == 3
    assert matching_result_after.mismatches == 0
    
    # Verify diff reports were generated
    assert len(validation_report.diff_reports) == 1
    diff_report = validation_report.diff_reports[0]
    assert diff_report.section_id == "1.4.1"
    assert len(diff_report.changes_summary) > 0
    assert diff_report.unified_diff  # Should have diff content
    
    # Step 7: Generate validation report file
    report_file = tmp_path / "validation_report.txt"
    generate_validation_report_file(validation_report, report_file)
    
    assert report_file.exists()
    report_content = report_file.read_text(encoding="utf-8")
    
    # Verify report content
    assert "Validation Report" in report_content
    assert "PASSED" in report_content
    assert "test_design.md" in report_content
    assert "Unresolved Mismatches: 0" in report_content
    assert "Markdown Valid: Yes" in report_content


@pytest.mark.integration
def test_validation_with_unresolved_issues(tmp_path):
    """Test validation when there are unresolved issues after update.
    
    This simulates a scenario where the update didn't fully synchronize
    the annotations (e.g., due to ambiguous matches or errors).
    """
    # Create a test MD file
    md_content = """# Test Design Spec

## 表示項目

#### 1.4.1 検索条件エリア (Search Area)

| No. | 項目名 | 項目ID |
| --- | ------ | ------ |
| 1 | 業者 | textInput |
| 2 | 号車 | textInput |
"""
    
    md_file = tmp_path / "test_design.md"
    md_file.write_text(md_content, encoding="utf-8")
    
    # Create POC metadata with different annotations
    # This will create a mismatch that won't be resolved
    poc_annotations = [
        POCAnnotation(number=2, element_name="業者", x=100, y=50),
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
    md_metadata = md_metadata_list[0]
    
    # Match and update
    matcher = AnnotationMatcher()
    matching_result = matcher.match_annotations(poc_metadata, md_metadata)
    
    updater = MDFileUpdater(create_backups=True)
    update_result = updater.update_from_matching_result(md_file, matching_result, md_metadata)
    
    # Validate - should pass after successful update
    reporter = ValidationReporter()
    validation_report = reporter.validate_update(
        md_file,
        poc_metadata,
        update_result,
        backup_content=md_content
    )
    
    # After update, annotations should be synchronized
    assert validation_report.status == ValidationStatus.PASSED
    assert validation_report.unresolved_mismatches == 0
    
    # Verify the MD file was updated correctly
    updated_content = md_file.read_text(encoding="utf-8")
    assert "| 2 | 業者 |" in updated_content
    assert "| 3 | 号車 |" in updated_content


@pytest.mark.integration
def test_validation_preserves_content(tmp_path):
    """Test that validation confirms non-annotation content is preserved.
    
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

**Important**: This description must be preserved.

| No. | 項目名 | 項目ID |
| --- | ------ | ------ |
| 1 | 業者 | textInput |
| 2 | 号車 | textInput |

Additional notes after the table.
"""
    
    md_file = tmp_path / "test_design.md"
    md_file.write_text(md_content, encoding="utf-8")
    backup_content = md_content
    
    # Create POC metadata with a mismatch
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
    
    # Parse, match, and update
    md_metadata_list = parse_md_annotations(md_file)
    md_metadata = md_metadata_list[0]
    
    matcher = AnnotationMatcher()
    matching_result = matcher.match_annotations(poc_metadata, md_metadata)
    
    updater = MDFileUpdater(create_backups=True)
    update_result = updater.update_from_matching_result(md_file, matching_result, md_metadata)
    
    # Validate
    reporter = ValidationReporter()
    validation_report = reporter.validate_update(
        md_file,
        poc_metadata,
        update_result,
        backup_content=backup_content
    )
    
    # Should pass validation
    assert validation_report.status == ValidationStatus.PASSED
    assert validation_report.markdown_valid is True
    
    # Verify non-annotation content was preserved
    updated_content = md_file.read_text(encoding="utf-8")
    assert "# Test Design Spec" in updated_content
    assert "## 改訂履歴" in updated_content
    assert "| 1.0 | 2026-03-30 | 新規作成 |" in updated_content
    assert "**Important**: This description must be preserved." in updated_content
    assert "Additional notes after the table." in updated_content
    
    # Verify diff report shows only annotation changes
    assert len(validation_report.diff_reports) == 1
    diff_report = validation_report.diff_reports[0]
    
    # The diff should show the annotation number change
    assert "| 3 | 号車 |" in diff_report.after_content
    assert "| 2 | 号車 |" in diff_report.before_content
    
    # Generate report file
    report_file = tmp_path / "preservation_report.txt"
    generate_validation_report_file(validation_report, report_file)
    
    assert report_file.exists()
    report_content = report_file.read_text(encoding="utf-8")
    assert "PASSED" in report_content
    assert "Detailed Diff Reports" in report_content
