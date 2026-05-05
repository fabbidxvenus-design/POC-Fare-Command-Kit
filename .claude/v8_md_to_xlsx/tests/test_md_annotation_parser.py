"""Unit tests for MD annotation parser.

Tests the MD annotation parsing functionality for the md-poc-annotation-sync bugfix.
"""
from pathlib import Path

import pytest

from v8_md_to_xlsx.parser.md_annotation_parser import (
    MDAnnotation,
    MDAnnotationMetadata,
    find_annotation_by_element_name,
    get_annotation_count,
    parse_md_annotations,
    parse_md_annotations_by_section,
)


class TestMDAnnotationParser:
    """Test suite for MD annotation parser."""
    
    def test_parse_driver_master_annotations(self):
        """Test parsing annotations from DriverMaster-基本設計_v2.md."""
        md_file = Path("v8_md_to_xlsx/design-specs/DriverMaster-基本設計_v2.md")
        
        if not md_file.exists():
            pytest.skip(f"MD file not found: {md_file}")
        
        # Parse annotations
        metadata_list = parse_md_annotations(md_file)
        
        # Should have 3 sections: 検索条件エリア, 一覧グリッド, 編集フォーム
        assert len(metadata_list) >= 3, f"Expected at least 3 sections, got {len(metadata_list)}"
        
        # Check section IDs
        section_ids = [m.section_id for m in metadata_list]
        assert "1.4.1" in section_ids
        assert "1.4.2" in section_ids
        assert "1.4.3" in section_ids
        
        # Check section names
        section_names = [m.section_name for m in metadata_list]
        assert "検索条件エリア" in section_names
        assert "一覧グリッド" in section_names
        assert "編集フォーム" in section_names
    
    def test_parse_search_area_annotations(self):
        """Test parsing annotations from search area section."""
        md_file = Path("v8_md_to_xlsx/design-specs/DriverMaster-基本設計_v2.md")
        
        if not md_file.exists():
            pytest.skip(f"MD file not found: {md_file}")
        
        # Parse annotations by section
        annotations_by_section = parse_md_annotations_by_section(
            md_file,
            section_filter="検索条件エリア"
        )
        
        # Should have search area section
        assert "検索条件エリア" in annotations_by_section
        
        search_annotations = annotations_by_section["検索条件エリア"]
        
        # Should have 3 annotations: 業者, 号車, ドライバー
        assert len(search_annotations) == 3
        
        # Check annotation numbers
        annotation_numbers = [ann.number for ann in search_annotations]
        assert annotation_numbers == [1, 2, 3]
        
        # Check element names
        element_names = [ann.element_name for ann in search_annotations]
        assert "業者" in element_names
        assert "号車" in element_names
        assert "ドライバー" in element_names
    
    def test_parse_edit_form_annotations(self):
        """Test parsing annotations from edit form section."""
        md_file = Path("v8_md_to_xlsx/design-specs/DriverMaster-基本設計_v2.md")
        
        if not md_file.exists():
            pytest.skip(f"MD file not found: {md_file}")
        
        # Parse annotations by section
        annotations_by_section = parse_md_annotations_by_section(
            md_file,
            section_filter="編集フォーム"
        )
        
        # Should have edit form section
        assert "編集フォーム" in annotations_by_section
        
        edit_annotations = annotations_by_section["編集フォーム"]
        
        # Should have 14 annotations (including hidden fields)
        assert len(edit_annotations) == 14
        
        # Check first annotation
        first_annotation = edit_annotations[0]
        assert first_annotation.number == 1
        assert first_annotation.element_name == "ドライバーCD"
        assert first_annotation.section == "編集フォーム"
    
    def test_get_annotation_count(self):
        """Test getting annotation counts per section."""
        md_file = Path("v8_md_to_xlsx/design-specs/DriverMaster-基本設計_v2.md")
        
        if not md_file.exists():
            pytest.skip(f"MD file not found: {md_file}")
        
        # Get annotation counts
        counts = get_annotation_count(md_file)
        
        # Check counts
        assert counts["検索条件エリア"] == 3
        assert counts["一覧グリッド"] == 13
        assert counts["編集フォーム"] == 14
    
    def test_find_annotation_by_element_name(self):
        """Test finding annotation by element name."""
        md_file = Path("v8_md_to_xlsx/design-specs/DriverMaster-基本設計_v2.md")
        
        if not md_file.exists():
            pytest.skip(f"MD file not found: {md_file}")
        
        # Find annotation for "業者"
        annotation = find_annotation_by_element_name(md_file, "業者")
        
        assert annotation is not None
        assert annotation.number == 1
        assert annotation.element_name == "業者"
        assert annotation.section == "検索条件エリア"
    
    def test_find_annotation_by_element_name_with_section_filter(self):
        """Test finding annotation by element name with section filter."""
        md_file = Path("v8_md_to_xlsx/design-specs/DriverMaster-基本設計_v2.md")
        
        if not md_file.exists():
            pytest.skip(f"MD file not found: {md_file}")
        
        # Find annotation for "ドライバーCD" in edit form
        annotation = find_annotation_by_element_name(
            md_file,
            "ドライバーCD",
            section_name="編集フォーム"
        )
        
        assert annotation is not None
        assert annotation.number == 1
        assert annotation.element_name == "ドライバーCD"
        assert annotation.section == "編集フォーム"
    
    def test_find_annotation_not_found(self):
        """Test finding annotation that doesn't exist."""
        md_file = Path("v8_md_to_xlsx/design-specs/DriverMaster-基本設計_v2.md")
        
        if not md_file.exists():
            pytest.skip(f"MD file not found: {md_file}")
        
        # Find annotation for non-existent element
        annotation = find_annotation_by_element_name(md_file, "存在しない項目")
        
        assert annotation is None
    
    def test_md_annotation_to_dict(self):
        """Test MDAnnotation to_dict conversion."""
        annotation = MDAnnotation(
            number=1,
            element_name="業者",
            section="検索条件エリア"
        )
        
        result = annotation.to_dict()
        
        assert result == {
            "number": 1,
            "elementName": "業者",
            "section": "検索条件エリア",
        }
    
    def test_md_annotation_metadata_to_dict(self):
        """Test MDAnnotationMetadata to_dict conversion."""
        annotations = [
            MDAnnotation(1, "業者", "検索条件エリア"),
            MDAnnotation(2, "号車", "検索条件エリア"),
        ]
        
        metadata = MDAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            annotations=annotations
        )
        
        result = metadata.to_dict()
        
        assert result == {
            "sectionId": "1.4.1",
            "sectionName": "検索条件エリア",
            "annotations": [
                {"number": 1, "elementName": "業者", "section": "検索条件エリア"},
                {"number": 2, "elementName": "号車", "section": "検索条件エリア"},
            ],
        }
    
    def test_parse_file_not_found(self):
        """Test parsing non-existent MD file."""
        md_file = Path("non_existent_file.md")
        
        with pytest.raises(FileNotFoundError):
            parse_md_annotations(md_file)
    
    def test_parse_tokuisaki_master_annotations(self):
        """Test parsing annotations from TokuisakiMaster-基本設計_v2.md."""
        md_file = Path("v8_md_to_xlsx/design-specs/TokuisakiMaster-基本設計_v2.md")
        
        if not md_file.exists():
            pytest.skip(f"MD file not found: {md_file}")
        
        # Parse annotations
        metadata_list = parse_md_annotations(md_file)
        
        # Should have at least 3 sections
        assert len(metadata_list) >= 3
        
        # Get annotation counts
        counts = get_annotation_count(md_file)
        
        # Verify counts are positive
        for section_name, count in counts.items():
            assert count > 0, f"Section {section_name} has no annotations"
    
    def test_annotation_equality(self):
        """Test MDAnnotation equality comparison."""
        ann1 = MDAnnotation(1, "業者", "検索条件エリア")
        ann2 = MDAnnotation(1, "業者", "検索条件エリア")
        ann3 = MDAnnotation(2, "号車", "検索条件エリア")
        
        assert ann1 == ann2
        assert ann1 != ann3
        assert ann1 != "not an annotation"
    
    def test_handle_malformed_table_rows(self):
        """Test handling of malformed table rows (missing No. or 項目名)."""
        # This test uses a real MD file but checks edge case handling
        md_file = Path("v8_md_to_xlsx/design-specs/DriverMaster-基本設計_v2.md")
        
        if not md_file.exists():
            pytest.skip(f"MD file not found: {md_file}")
        
        # Parse annotations - should not raise exceptions
        metadata_list = parse_md_annotations(md_file)
        
        # All annotations should have valid numbers and element names
        for metadata in metadata_list:
            for annotation in metadata.annotations:
                assert annotation.number > 0
                assert annotation.element_name != ""
