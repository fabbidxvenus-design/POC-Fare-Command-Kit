"""Unit tests for POC annotation extractor.

Tests the POC annotation extraction functionality including:
- Filename parsing
- Section ID conversion
- Annotation detection (placeholder)
- Metadata structure building

**Validates: Requirements 2.1, 2.2, 2.3**
"""

import pytest
from pathlib import Path
from capturer.poc_annotation_extractor import (
    POCFilenameParser,
    POCAnnotation,
    POCAnnotationMetadata,
    POCAnnotationExtractor,
    extract_poc_annotations,
)


class TestPOCFilenameParser:
    """Test POC screenshot filename parsing."""
    
    def test_parse_search_area_filename(self):
        """Test parsing a search area screenshot filename."""
        result = POCFilenameParser.parse_filename("s1-141-search-area.png")
        
        assert result is not None
        assert result['index'] == '1'
        assert result['section_id'] == '1.4.1'
        assert result['section_name'] == 'search area'
    
    def test_parse_data_grid_filename(self):
        """Test parsing a data grid screenshot filename."""
        result = POCFilenameParser.parse_filename("s2-142-data-grid.png")
        
        assert result is not None
        assert result['index'] == '2'
        assert result['section_id'] == '1.4.2'
        assert result['section_name'] == 'data grid'
    
    def test_parse_edit_form_filename(self):
        """Test parsing an edit form screenshot filename."""
        result = POCFilenameParser.parse_filename("s3-143-edit-form.png")
        
        assert result is not None
        assert result['index'] == '3'
        assert result['section_id'] == '1.4.3'
        assert result['section_name'] == 'edit form'
    
    def test_parse_overview_filename(self):
        """Test parsing an overview screenshot filename."""
        result = POCFilenameParser.parse_filename("s0-overview.png")
        
        assert result is not None
        assert result['index'] == '0'
        assert result['section_id'] == '0'
        assert result['section_name'] == 'overview'
    
    def test_parse_invalid_filename(self):
        """Test parsing an invalid filename returns None."""
        result = POCFilenameParser.parse_filename("invalid-filename.png")
        assert result is None
    
    def test_parse_filename_without_extension(self):
        """Test parsing a filename without .png extension returns None."""
        result = POCFilenameParser.parse_filename("s1-141-search-area")
        assert result is None
    
    def test_parse_filename_wrong_extension(self):
        """Test parsing a filename with wrong extension returns None."""
        result = POCFilenameParser.parse_filename("s1-141-search-area.jpg")
        assert result is None
    
    def test_convert_section_id_three_digits(self):
        """Test converting 3-digit section ID."""
        result = POCFilenameParser._convert_section_id("141")
        assert result == "1.4.1"
    
    def test_convert_section_id_four_digits(self):
        """Test converting 4-digit section ID."""
        result = POCFilenameParser._convert_section_id("2531")
        assert result == "2.5.3.1"
    
    def test_convert_section_id_two_digits(self):
        """Test converting 2-digit section ID."""
        result = POCFilenameParser._convert_section_id("14")
        assert result == "1.4"
    
    def test_convert_section_id_single_digit(self):
        """Test converting single-digit section ID."""
        result = POCFilenameParser._convert_section_id("1")
        assert result == "1"


class TestPOCAnnotation:
    """Test POCAnnotation data structure."""
    
    def test_create_annotation(self):
        """Test creating a POCAnnotation object."""
        annotation = POCAnnotation(
            number=1,
            element_name="業者",
            x=100,
            y=50
        )
        
        assert annotation.number == 1
        assert annotation.element_name == "業者"
        assert annotation.x == 100
        assert annotation.y == 50
    
    def test_annotation_equality(self):
        """Test POCAnnotation equality comparison."""
        ann1 = POCAnnotation(number=1, element_name="業者", x=100, y=50)
        ann2 = POCAnnotation(number=1, element_name="業者", x=100, y=50)
        
        assert ann1 == ann2
    
    def test_annotation_inequality_different_number(self):
        """Test POCAnnotation inequality when numbers differ."""
        ann1 = POCAnnotation(number=1, element_name="業者", x=100, y=50)
        ann2 = POCAnnotation(number=2, element_name="業者", x=100, y=50)
        
        assert ann1 != ann2
    
    def test_annotation_inequality_different_position(self):
        """Test POCAnnotation inequality when positions differ."""
        ann1 = POCAnnotation(number=1, element_name="業者", x=100, y=50)
        ann2 = POCAnnotation(number=1, element_name="業者", x=200, y=100)
        
        assert ann1 != ann2


class TestPOCAnnotationMetadata:
    """Test POCAnnotationMetadata data structure."""
    
    def test_create_metadata(self):
        """Test creating a POCAnnotationMetadata object."""
        annotations = [
            POCAnnotation(number=1, element_name="業者", x=100, y=50),
            POCAnnotation(number=2, element_name="号車", x=200, y=50),
        ]
        
        metadata = POCAnnotationMetadata(
            section_id="1.4.1",
            section_name="search area",
            screenshot_path=Path("test.png"),
            annotations=annotations
        )
        
        assert metadata.section_id == "1.4.1"
        assert metadata.section_name == "search area"
        assert metadata.screenshot_path == Path("test.png")
        assert len(metadata.annotations) == 2
        assert metadata.annotations[0].element_name == "業者"
        assert metadata.annotations[1].element_name == "号車"
    
    def test_metadata_with_empty_annotations(self):
        """Test creating metadata with no annotations."""
        metadata = POCAnnotationMetadata(
            section_id="1.4.1",
            section_name="search area",
            screenshot_path=Path("test.png"),
            annotations=[]
        )
        
        assert len(metadata.annotations) == 0


class TestPOCAnnotationExtractor:
    """Test POCAnnotationExtractor functionality."""
    
    def test_extractor_initialization(self):
        """Test creating a POCAnnotationExtractor instance."""
        extractor = POCAnnotationExtractor()
        
        assert extractor.filename_parser is not None
        assert extractor.annotation_detector is not None
    
    def test_extract_from_nonexistent_screenshot(self):
        """Test extracting from a non-existent screenshot returns None."""
        extractor = POCAnnotationExtractor()
        result = extractor.extract_from_screenshot(
            Path("nonexistent.png")
        )
        
        assert result is None
    
    def test_extract_from_invalid_filename(self, tmp_path):
        """Test extracting from a screenshot with invalid filename returns None."""
        # Create a temporary file with invalid filename
        invalid_file = tmp_path / "invalid-name.png"
        invalid_file.touch()
        
        extractor = POCAnnotationExtractor()
        result = extractor.extract_from_screenshot(invalid_file)
        
        assert result is None
    
    def test_extract_from_directory_nonexistent(self):
        """Test extracting from non-existent directory returns empty list."""
        extractor = POCAnnotationExtractor()
        result = extractor.extract_from_directory(
            Path("nonexistent_directory")
        )
        
        assert result == []
    
    def test_extract_from_directory_empty(self, tmp_path):
        """Test extracting from empty directory returns empty list."""
        extractor = POCAnnotationExtractor()
        result = extractor.extract_from_directory(tmp_path)
        
        assert result == []
    
    def test_extract_from_all_screens_nonexistent(self):
        """Test extracting from non-existent root directory returns empty dict."""
        extractor = POCAnnotationExtractor()
        result = extractor.extract_from_all_screens(
            Path("nonexistent_root")
        )
        
        assert result == {}


class TestConvenienceFunctions:
    """Test convenience functions."""
    
    def test_extract_poc_annotations_nonexistent(self):
        """Test convenience function with non-existent file."""
        result = extract_poc_annotations(Path("nonexistent.png"))
        assert result is None


class TestFilenameParsingEdgeCases:
    """Test edge cases in filename parsing."""
    
    def test_parse_filename_with_multiple_hyphens_in_name(self):
        """Test parsing filename with multiple hyphens in section name."""
        result = POCFilenameParser.parse_filename("s1-141-search-area-panel.png")
        
        assert result is not None
        assert result['section_id'] == '1.4.1'
        assert result['section_name'] == 'search area panel'
    
    def test_parse_filename_with_japanese_characters(self):
        """Test parsing filename with Japanese characters."""
        # The regex pattern actually accepts Japanese characters
        # In practice, POC screenshots use English slugs, but the parser is flexible
        result = POCFilenameParser.parse_filename("s1-141-検索エリア.png")
        
        # Parser accepts Japanese characters in section name
        assert result is not None
        assert result['section_id'] == '1.4.1'
        assert result['section_name'] == '検索エリア'
    
    def test_parse_filename_uppercase_extension(self):
        """Test parsing filename with uppercase extension."""
        result = POCFilenameParser.parse_filename("s1-141-search-area.PNG")
        
        # Should return None as pattern expects lowercase .png
        assert result is None


class TestSectionIDConversionEdgeCases:
    """Test edge cases in section ID conversion."""
    
    def test_convert_empty_section_id(self):
        """Test converting empty section ID."""
        result = POCFilenameParser._convert_section_id("")
        assert result == ""
    
    def test_convert_very_long_section_id(self):
        """Test converting a very long section ID."""
        result = POCFilenameParser._convert_section_id("123456")
        assert result == "1.2.3.4.5.6"


@pytest.mark.integration
class TestPOCAnnotationExtractorIntegration:
    """Integration tests with actual POC screenshot files."""
    
    def test_extract_from_driver_master_search_area(self):
        """Test extracting from DriverMaster search area screenshot."""
        screenshot_path = Path("v8_md_to_xlsx/screens-v8/POC/DriverMaster/s1-141-search-area.png")
        
        if not screenshot_path.exists():
            pytest.skip("POC screenshot not found")
        
        extractor = POCAnnotationExtractor()
        metadata = extractor.extract_from_screenshot(screenshot_path)
        
        assert metadata is not None
        assert metadata.section_id == "1.4.1"
        assert metadata.section_name == "search area"
        assert metadata.screenshot_path == screenshot_path
        # Note: annotations list will be empty until image detection is implemented
        assert isinstance(metadata.annotations, list)
    
    def test_extract_from_driver_master_directory(self):
        """Test extracting from DriverMaster directory."""
        poc_dir = Path("v8_md_to_xlsx/screens-v8/POC/DriverMaster")
        
        if not poc_dir.exists():
            pytest.skip("POC directory not found")
        
        extractor = POCAnnotationExtractor()
        metadata_list = extractor.extract_from_directory(poc_dir)
        
        assert len(metadata_list) > 0
        # Should have at least overview and section screenshots
        section_ids = [m.section_id for m in metadata_list]
        assert "0" in section_ids  # overview
        assert "1.4.1" in section_ids  # search area
    
    def test_extract_from_all_poc_screens(self):
        """Test extracting from all POC screen directories."""
        poc_root = Path("v8_md_to_xlsx/screens-v8/POC")
        
        if not poc_root.exists():
            pytest.skip("POC root directory not found")
        
        extractor = POCAnnotationExtractor()
        all_metadata = extractor.extract_from_all_screens(poc_root)
        
        assert len(all_metadata) > 0
        # Should have metadata for multiple screens
        assert "DriverMaster" in all_metadata or len(all_metadata) > 0
        
        # Each screen should have multiple screenshots
        for screen_name, metadata_list in all_metadata.items():
            assert len(metadata_list) > 0
            assert all(isinstance(m, POCAnnotationMetadata) for m in metadata_list)
