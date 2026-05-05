"""Integration tests for MD annotation parser.

Tests the MD annotation parser on all affected MD files from the bugfix spec.
"""
from pathlib import Path

import pytest

from v8_md_to_xlsx.parser.md_annotation_parser import (
    get_annotation_count,
    parse_md_annotations,
    parse_md_annotations_by_section,
)


class TestMDAnnotationIntegration:
    """Integration tests for MD annotation parser on affected files."""
    
    # List of affected MD files from bugfix spec
    AFFECTED_FILES = [
        "DriverMaster-基本設計_v2.md",
        "TokuisakiMaster-基本設計_v2.md",
        "InvoiceRegistration-基本設計_v2.md",
        "InvoiceTableRegistration-基本設計_v2.md",
        "KeyboardInvoiceRegistration-基本設計_v2.md",
        "OkurijoHaisyaEdit-基本設計_v2.md",
    ]
    
    @pytest.mark.parametrize("filename", AFFECTED_FILES)
    def test_parse_all_affected_files(self, filename):
        """Test parsing annotations from all affected MD files."""
        md_file = Path(f"v8_md_to_xlsx/design-specs/{filename}")
        
        if not md_file.exists():
            pytest.skip(f"MD file not found: {md_file}")
        
        # Parse annotations - should not raise exceptions
        metadata_list = parse_md_annotations(md_file)
        
        # Should have at least one section
        assert len(metadata_list) > 0, f"No sections found in {filename}"
        
        # All sections should have valid structure
        for metadata in metadata_list:
            assert metadata.section_id or metadata.section_name, \
                f"Invalid section in {filename}: {metadata}"
            assert isinstance(metadata.annotations, list), \
                f"Invalid annotations in {filename}: {metadata}"
    
    @pytest.mark.parametrize("filename", AFFECTED_FILES)
    def test_annotation_counts_positive(self, filename):
        """Test that all sections have positive annotation counts."""
        md_file = Path(f"v8_md_to_xlsx/design-specs/{filename}")
        
        if not md_file.exists():
            pytest.skip(f"MD file not found: {md_file}")
        
        # Get annotation counts
        counts = get_annotation_count(md_file)
        
        # All sections should have at least one annotation
        for section_name, count in counts.items():
            assert count > 0, \
                f"Section '{section_name}' in {filename} has no annotations"
    
    @pytest.mark.parametrize("filename", AFFECTED_FILES)
    def test_annotations_have_valid_numbers(self, filename):
        """Test that all annotations have valid numbers (positive integers)."""
        md_file = Path(f"v8_md_to_xlsx/design-specs/{filename}")
        
        if not md_file.exists():
            pytest.skip(f"MD file not found: {md_file}")
        
        # Parse annotations
        metadata_list = parse_md_annotations(md_file)
        
        # Check all annotations
        for metadata in metadata_list:
            for annotation in metadata.annotations:
                assert annotation.number > 0, \
                    f"Invalid annotation number in {filename}: {annotation}"
                assert isinstance(annotation.number, int), \
                    f"Annotation number is not an integer in {filename}: {annotation}"
    
    @pytest.mark.parametrize("filename", AFFECTED_FILES)
    def test_annotations_have_element_names(self, filename):
        """Test that all annotations have element names."""
        md_file = Path(f"v8_md_to_xlsx/design-specs/{filename}")
        
        if not md_file.exists():
            pytest.skip(f"MD file not found: {md_file}")
        
        # Parse annotations
        metadata_list = parse_md_annotations(md_file)
        
        # Check all annotations
        for metadata in metadata_list:
            for annotation in metadata.annotations:
                assert annotation.element_name, \
                    f"Missing element name in {filename}: {annotation}"
                assert isinstance(annotation.element_name, str), \
                    f"Element name is not a string in {filename}: {annotation}"
    
    def test_driver_master_specific_annotations(self):
        """Test specific annotations in DriverMaster file."""
        md_file = Path("v8_md_to_xlsx/design-specs/DriverMaster-基本設計_v2.md")
        
        if not md_file.exists():
            pytest.skip(f"MD file not found: {md_file}")
        
        # Parse annotations by section
        annotations_by_section = parse_md_annotations_by_section(md_file)
        
        # Check search area
        search_annotations = annotations_by_section.get("検索条件エリア", [])
        assert len(search_annotations) == 3
        
        element_names = [ann.element_name for ann in search_annotations]
        assert "業者" in element_names
        assert "号車" in element_names
        assert "ドライバー" in element_names
        
        # Check edit form
        edit_annotations = annotations_by_section.get("編集フォーム", [])
        assert len(edit_annotations) == 14
        
        # First annotation should be "ドライバーCD"
        assert edit_annotations[0].element_name == "ドライバーCD"
        assert edit_annotations[0].number == 1
    
    def test_tokuisaki_master_specific_annotations(self):
        """Test specific annotations in TokuisakiMaster file."""
        md_file = Path("v8_md_to_xlsx/design-specs/TokuisakiMaster-基本設計_v2.md")
        
        if not md_file.exists():
            pytest.skip(f"MD file not found: {md_file}")
        
        # Get annotation counts
        counts = get_annotation_count(md_file)
        
        # TokuisakiMaster should have these sections
        assert "検索条件エリア" in counts
        assert "一覧グリッド" in counts
        assert "編集フォーム" in counts
        
        # Check counts are reasonable
        assert counts["検索条件エリア"] > 0
        assert counts["一覧グリッド"] > 0
        assert counts["編集フォーム"] > 0
    
    def test_to_dict_conversion(self):
        """Test that all parsed annotations can be converted to dict."""
        md_file = Path("v8_md_to_xlsx/design-specs/DriverMaster-基本設計_v2.md")
        
        if not md_file.exists():
            pytest.skip(f"MD file not found: {md_file}")
        
        # Parse annotations
        metadata_list = parse_md_annotations(md_file)
        
        # Convert all to dict - should not raise exceptions
        for metadata in metadata_list:
            metadata_dict = metadata.to_dict()
            
            # Check structure
            assert "sectionId" in metadata_dict
            assert "sectionName" in metadata_dict
            assert "annotations" in metadata_dict
            assert isinstance(metadata_dict["annotations"], list)
            
            # Check annotations
            for ann_dict in metadata_dict["annotations"]:
                assert "number" in ann_dict
                assert "elementName" in ann_dict
                assert "section" in ann_dict
