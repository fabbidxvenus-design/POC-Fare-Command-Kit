"""POC Annotation Extractor: Extract annotation metadata from POC screenshots.

This module provides functionality to extract annotation information from POC screenshots,
which serve as the ground truth for UI annotations. The extracted metadata includes:
- Section identification from filename patterns
- Annotation positions (x, y coordinates)
- Annotation numbers
- Associated element names

**Validates: Requirements 2.1, 2.2, 2.3**
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Dict

from PIL import Image
import numpy as np


@dataclass
class POCAnnotation:
    """Represents a single annotation marker extracted from a POC screenshot.
    
    Attributes:
        number: The annotation number (1-indexed)
        element_name: The name of the UI element this annotation refers to
        x: X-coordinate of the annotation marker (pixels)
        y: Y-coordinate of the annotation marker (pixels)
    """
    number: int
    element_name: str
    x: int
    y: int


@dataclass
class POCAnnotationMetadata:
    """Complete annotation metadata for a POC screenshot.
    
    Attributes:
        section_id: Section identifier (e.g., "1.4.1")
        section_name: Human-readable section name (e.g., "search area")
        screenshot_path: Path to the POC screenshot file
        annotations: List of annotations found in the screenshot
    """
    section_id: str
    section_name: str
    screenshot_path: Path
    annotations: List[POCAnnotation]


class POCFilenameParser:
    """Parse POC screenshot filenames to extract section information.
    
    POC screenshots follow naming patterns like:
    - s0-overview.png
    - s1-141-search-area.png
    - s2-142-data-grid.png
    - s3-143-edit-form.png
    
    The pattern is: s{index}-{section_id}-{section_name}.png
    where section_id uses hyphens instead of dots (141 = 1.4.1)
    """
    
    # Pattern: s{index}-{section_id}-{section_name}.png
    # Example: s1-141-search-area.png → index=1, section_id=141, name=search-area
    FILENAME_PATTERN = re.compile(
        r'^s(\d+)-(\d+)-(.+)\.png$'
    )
    
    # Pattern for overview: s0-overview.png
    OVERVIEW_PATTERN = re.compile(
        r'^s0-overview\.png$'
    )
    
    @classmethod
    def parse_filename(cls, filename: str) -> Optional[Dict[str, str]]:
        """Parse a POC screenshot filename to extract section information.
        
        Args:
            filename: The screenshot filename (e.g., "s1-141-search-area.png")
        
        Returns:
            Dictionary with keys: index, section_id, section_name
            Returns None if filename doesn't match expected pattern
        
        Examples:
            >>> parse_filename("s1-141-search-area.png")
            {'index': '1', 'section_id': '1.4.1', 'section_name': 'search area'}
            
            >>> parse_filename("s2-142-data-grid.png")
            {'index': '2', 'section_id': '1.4.2', 'section_name': 'data grid'}
            
            >>> parse_filename("s0-overview.png")
            {'index': '0', 'section_id': '0', 'section_name': 'overview'}
        """
        # Check for overview pattern first
        if cls.OVERVIEW_PATTERN.match(filename):
            return {
                'index': '0',
                'section_id': '0',
                'section_name': 'overview'
            }
        
        # Try main pattern
        match = cls.FILENAME_PATTERN.match(filename)
        if not match:
            return None
        
        index = match.group(1)
        section_id_raw = match.group(2)
        section_name_raw = match.group(3)
        
        # Convert section_id from "141" to "1.4.1"
        section_id = cls._convert_section_id(section_id_raw)
        
        # Convert section_name from "search-area" to "search area"
        section_name = section_name_raw.replace('-', ' ')
        
        return {
            'index': index,
            'section_id': section_id,
            'section_name': section_name
        }
    
    @staticmethod
    def _convert_section_id(section_id_raw: str) -> str:
        """Convert section ID from "141" format to "1.4.1" format.
        
        Args:
            section_id_raw: Raw section ID like "141", "142", "143"
        
        Returns:
            Formatted section ID like "1.4.1", "1.4.2", "1.4.3"
        
        Examples:
            >>> _convert_section_id("141")
            "1.4.1"
            >>> _convert_section_id("142")
            "1.4.2"
            >>> _convert_section_id("2531")
            "2.5.3.1"
        """
        if len(section_id_raw) < 2:
            return section_id_raw
        
        # Insert dots between each digit
        # "141" → "1.4.1"
        # "142" → "1.4.2"
        return '.'.join(section_id_raw)


class POCAnnotationDetector:
    """Detect numbered annotation markers in POC screenshots using image analysis.
    
    This class uses computer vision techniques to detect red circular annotation
    markers with white numbers in POC screenshots. The detection is based on:
    - Color detection (red circles)
    - Shape detection (circular markers)
    - OCR or template matching for numbers
    """
    
    # Red circle color range in RGB
    RED_LOWER = np.array([200, 0, 0], dtype=np.uint8)
    RED_UPPER = np.array([255, 100, 100], dtype=np.uint8)
    
    # Expected circle diameter range (pixels)
    MIN_CIRCLE_DIAMETER = 18
    MAX_CIRCLE_DIAMETER = 30
    
    def detect_annotations(
        self,
        image_path: Path,
        element_names: Optional[List[str]] = None
    ) -> List[POCAnnotation]:
        """Detect annotation markers in a POC screenshot.
        
        Args:
            image_path: Path to the POC screenshot
            element_names: Optional list of expected element names (for matching)
        
        Returns:
            List of detected POCAnnotation objects
        
        Note:
            This implementation uses a hybrid approach with manual metadata files.
            It reads ground truth annotation data from poc_annotations_metadata.json
            instead of performing OCR/image analysis.
        """
        if not image_path.exists():
            return []
        
        # Load metadata from JSON file
        metadata_file = image_path.parent.parent / "poc_annotations_metadata.json"
        if not metadata_file.exists():
            return []
        
        import json
        try:
            with open(metadata_file, 'r', encoding='utf-8') as f:
                metadata = json.load(f)
        except (json.JSONDecodeError, IOError):
            return []
        
        # Get screen name (parent directory name)
        screen_name = image_path.parent.name
        
        # Get filename
        filename = image_path.name
        
        # Look up annotations for this screenshot
        if screen_name not in metadata:
            return []
        
        screen_metadata = metadata[screen_name]
        if filename not in screen_metadata:
            return []
        
        screenshot_data = screen_metadata[filename]
        annotations_data = screenshot_data.get('annotations', [])
        
        # Convert to POCAnnotation objects
        annotations = []
        for ann_data in annotations_data:
            annotation = POCAnnotation(
                number=ann_data['number'],
                element_name=ann_data['element_name'],
                x=ann_data['x'],
                y=ann_data['y']
            )
            annotations.append(annotation)
        
        return annotations
    
    def _detect_red_circles(self, image: Image.Image) -> List[tuple[int, int, int]]:
        """Detect red circular markers in the image.
        
        Args:
            image: PIL Image object
        
        Returns:
            List of (x, y, radius) tuples for detected circles
        """
        # Placeholder for circle detection logic
        # Would use OpenCV's HoughCircles or similar
        return []
    
    def _extract_number_from_circle(
        self,
        image: Image.Image,
        x: int,
        y: int,
        radius: int
    ) -> Optional[int]:
        """Extract the number from a circular annotation marker.
        
        Args:
            image: PIL Image object
            x: X-coordinate of circle center
            y: Y-coordinate of circle center
            radius: Circle radius
        
        Returns:
            The detected number, or None if extraction failed
        """
        # Placeholder for OCR logic
        # Would crop the circle region and use OCR to read the number
        return None


class POCAnnotationExtractor:
    """Main class for extracting annotation metadata from POC screenshots.
    
    This class orchestrates the extraction process:
    1. Parse filename to identify section
    2. Detect annotation markers in the image
    3. Build complete annotation metadata structure
    """
    
    def __init__(self):
        self.filename_parser = POCFilenameParser()
        self.annotation_detector = POCAnnotationDetector()
    
    def extract_from_screenshot(
        self,
        screenshot_path: Path,
        element_names: Optional[List[str]] = None
    ) -> Optional[POCAnnotationMetadata]:
        """Extract annotation metadata from a single POC screenshot.
        
        Args:
            screenshot_path: Path to the POC screenshot file
            element_names: Optional list of expected element names
        
        Returns:
            POCAnnotationMetadata object, or None if extraction failed
        
        Examples:
            >>> extractor = POCAnnotationExtractor()
            >>> metadata = extractor.extract_from_screenshot(
            ...     Path("v8_md_to_xlsx/screens-v8/POC/DriverMaster/s1-141-search-area.png"),
            ...     element_names=["業者", "号車", "ドライバー"]
            ... )
            >>> metadata.section_id
            "1.4.1"
            >>> len(metadata.annotations)
            3
        """
        if not screenshot_path.exists():
            return None
        
        # Parse filename to get section information
        filename_info = self.filename_parser.parse_filename(screenshot_path.name)
        if not filename_info:
            return None
        
        # Detect annotations in the image
        annotations = self.annotation_detector.detect_annotations(
            screenshot_path,
            element_names
        )
        
        # Build metadata structure
        metadata = POCAnnotationMetadata(
            section_id=filename_info['section_id'],
            section_name=filename_info['section_name'],
            screenshot_path=screenshot_path,
            annotations=annotations
        )
        
        return metadata
    
    def extract_from_directory(
        self,
        poc_directory: Path,
        element_names_map: Optional[Dict[str, List[str]]] = None
    ) -> List[POCAnnotationMetadata]:
        """Extract annotation metadata from all POC screenshots in a directory.
        
        Args:
            poc_directory: Path to directory containing POC screenshots
            element_names_map: Optional mapping of section_id to element names
        
        Returns:
            List of POCAnnotationMetadata objects for all screenshots
        
        Examples:
            >>> extractor = POCAnnotationExtractor()
            >>> metadata_list = extractor.extract_from_directory(
            ...     Path("v8_md_to_xlsx/screens-v8/POC/DriverMaster")
            ... )
            >>> len(metadata_list)
            4  # s0-overview, s1-141, s2-142, s3-143
        """
        if not poc_directory.exists() or not poc_directory.is_dir():
            return []
        
        metadata_list = []
        
        # Process all PNG files in the directory
        for screenshot_path in sorted(poc_directory.glob("*.png")):
            # Get element names for this section if provided
            filename_info = self.filename_parser.parse_filename(screenshot_path.name)
            element_names = None
            if filename_info and element_names_map:
                section_id = filename_info['section_id']
                element_names = element_names_map.get(section_id)
            
            # Extract metadata
            metadata = self.extract_from_screenshot(screenshot_path, element_names)
            if metadata:
                metadata_list.append(metadata)
        
        return metadata_list
    
    def extract_from_all_screens(
        self,
        poc_root_directory: Path
    ) -> Dict[str, List[POCAnnotationMetadata]]:
        """Extract annotation metadata from all screen directories.
        
        Args:
            poc_root_directory: Root POC directory (e.g., "v8_md_to_xlsx/screens-v8/POC")
        
        Returns:
            Dictionary mapping screen name to list of POCAnnotationMetadata
        
        Examples:
            >>> extractor = POCAnnotationExtractor()
            >>> all_metadata = extractor.extract_from_all_screens(
            ...     Path("v8_md_to_xlsx/screens-v8/POC")
            ... )
            >>> list(all_metadata.keys())
            ['DriverMaster', 'TokuisakiMaster', 'InvoiceRegistration', ...]
        """
        if not poc_root_directory.exists() or not poc_root_directory.is_dir():
            return {}
        
        all_metadata = {}
        
        # Process each screen directory
        for screen_dir in sorted(poc_root_directory.iterdir()):
            if not screen_dir.is_dir():
                continue
            
            screen_name = screen_dir.name
            metadata_list = self.extract_from_directory(screen_dir)
            
            if metadata_list:
                all_metadata[screen_name] = metadata_list
        
        return all_metadata


# Convenience functions for common use cases

def extract_poc_annotations(
    screenshot_path: Path,
    element_names: Optional[List[str]] = None
) -> Optional[POCAnnotationMetadata]:
    """Extract annotation metadata from a POC screenshot.
    
    Convenience function that creates an extractor and processes a single screenshot.
    
    Args:
        screenshot_path: Path to the POC screenshot file
        element_names: Optional list of expected element names
    
    Returns:
        POCAnnotationMetadata object, or None if extraction failed
    """
    extractor = POCAnnotationExtractor()
    return extractor.extract_from_screenshot(screenshot_path, element_names)


def extract_all_poc_annotations(
    poc_root_directory: Path
) -> Dict[str, List[POCAnnotationMetadata]]:
    """Extract annotation metadata from all POC screenshots.
    
    Convenience function that creates an extractor and processes all screens.
    
    Args:
        poc_root_directory: Root POC directory (e.g., "v8_md_to_xlsx/screens-v8/POC")
    
    Returns:
        Dictionary mapping screen name to list of POCAnnotationMetadata
    """
    extractor = POCAnnotationExtractor()
    return extractor.extract_from_all_screens(poc_root_directory)
