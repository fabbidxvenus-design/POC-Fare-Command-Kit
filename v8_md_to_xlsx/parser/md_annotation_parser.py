"""MD file annotation parser for POC-MD synchronization.

Extracts annotation metadata from MD design specification files:
- Parses table rows with "No." column (annotation numbers)
- Extracts element names from "項目名" column
- Identifies section IDs from subsection headers
- Builds annotation metadata structure for comparison with POC screenshots

This module is part of the md-poc-annotation-sync bugfix implementation.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .section_extractor import find_subsections
from .table_parser import parse_md_tables


class MDAnnotation:
    """Represents a single annotation in an MD file.
    
    Attributes:
        number: Annotation number (e.g., 1, 2, 3)
        element_name: Name of the UI element (e.g., "業者", "ドライバーCD")
        section: Section name (e.g., "検索条件エリア", "編集フォーム")
    """
    
    def __init__(self, number: int, element_name: str, section: str):
        self.number = number
        self.element_name = element_name
        self.section = section
    
    def __repr__(self) -> str:
        return f"MDAnnotation(number={self.number}, element_name='{self.element_name}', section='{self.section}')"
    
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, MDAnnotation):
            return False
        return (
            self.number == other.number
            and self.element_name == other.element_name
            and self.section == other.section
        )
    
    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "number": self.number,
            "elementName": self.element_name,
            "section": self.section,
        }


class MDAnnotationMetadata:
    """Annotation metadata for a specific section in an MD file.
    
    Attributes:
        section_id: Section identifier (e.g., "1.4.1", "1.4.2", "1.4.3")
        section_name: Human-readable section name (e.g., "検索条件エリア")
        annotations: List of annotations in this section
    """
    
    def __init__(self, section_id: str, section_name: str, annotations: list[MDAnnotation]):
        self.section_id = section_id
        self.section_name = section_name
        self.annotations = annotations
    
    def __repr__(self) -> str:
        return f"MDAnnotationMetadata(section_id='{self.section_id}', section_name='{self.section_name}', annotations={len(self.annotations)})"
    
    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "sectionId": self.section_id,
            "sectionName": self.section_name,
            "annotations": [ann.to_dict() for ann in self.annotations],
        }


def parse_md_annotations(md_file_path: Path) -> list[MDAnnotationMetadata]:
    """Parse MD design spec file and extract annotation metadata.
    
    This function:
    1. Reads the MD file
    2. Finds subsections under "表示項目" (Display Items)
    3. Parses tables in each subsection
    4. Extracts annotation numbers (No. column) and element names (項目名 column)
    5. Builds annotation metadata structure
    
    Args:
        md_file_path: Path to MD design specification file
    
    Returns:
        List of MDAnnotationMetadata objects, one per subsection
    
    Raises:
        FileNotFoundError: If MD file does not exist
        ValueError: If MD file has malformed structure
    """
    if not md_file_path.exists():
        raise FileNotFoundError(f"MD file not found: {md_file_path}")
    
    # Read file content
    with open(md_file_path, "r", encoding="utf-8") as f:
        lines = [line.rstrip("\n\r") for line in f]
    
    # Find subsections under "表示項目" (Display Items)
    # These are typically at level 4 (####) like:
    # #### 1.4.1 検索条件エリア (Search Area)
    # #### 1.4.2 一覧グリッド (Data Grid)
    # #### 1.4.3 編集フォーム (Edit Form)
    subsections = find_subsections(lines, "表示項目", subsection_level=4)
    
    if not subsections:
        # No subsections found - return empty list
        return []
    
    metadata_list: list[MDAnnotationMetadata] = []
    
    for title, (start, end) in subsections.items():
        # Extract section ID and name from title
        # Example: "1.4.1 検索条件エリア (Search Area)" -> section_id="1.4.1", section_name="検索条件エリア"
        section_id, section_name = _parse_section_title(title)
        
        # Parse tables in this subsection
        tables = parse_md_tables(lines[start:end])
        
        if not tables:
            # No tables found in this subsection - skip
            continue
        
        # Extract annotations from the first table
        # (typically there's only one table per subsection)
        annotations = _extract_annotations_from_table(tables[0], section_name)
        
        # Create metadata object
        metadata = MDAnnotationMetadata(
            section_id=section_id,
            section_name=section_name,
            annotations=annotations,
        )
        metadata_list.append(metadata)
    
    return metadata_list


def _parse_section_title(title: str) -> tuple[str, str]:
    """Parse section title to extract section ID and name.
    
    Examples:
        "1.4.1 検索条件エリア (Search Area)" -> ("1.4.1", "検索条件エリア")
        "1.4.2 一覧グリッド" -> ("1.4.2", "一覧グリッド")
        "検索条件エリア" -> ("", "検索条件エリア")
    
    Args:
        title: Section title string
    
    Returns:
        Tuple of (section_id, section_name)
    """
    # Pattern: "1.4.1 検索条件エリア (Search Area)"
    # Extract: section_id="1.4.1", section_name="検索条件エリア"
    match = re.match(r"^(\d+(?:\.\d+)*)\s+(.+?)(?:\s*\([^)]+\))?$", title)
    
    if match:
        section_id = match.group(1)
        section_name = match.group(2).strip()
        return section_id, section_name
    
    # No section ID found - use empty string
    # Remove parenthesized English translation if present
    section_name = re.sub(r"\s*\([^)]+\)$", "", title).strip()
    return "", section_name


def _extract_annotations_from_table(
    table: list[dict[str, str]],
    section_name: str,
) -> list[MDAnnotation]:
    """Extract annotations from a parsed MD table.
    
    Args:
        table: Parsed table (list of row dicts)
        section_name: Section name for context
    
    Returns:
        List of MDAnnotation objects
    """
    annotations: list[MDAnnotation] = []
    
    for row in table:
        # Extract annotation number from "No." column
        no_str = (row.get("No.") or "").strip()
        
        if not no_str:
            # No annotation number - skip this row
            continue
        
        # Handle edge case: "No." column might contain non-numeric values
        # (e.g., "-", "N/A", or malformed data)
        if not no_str.isdigit():
            # Skip non-numeric annotation numbers
            continue
        
        annotation_number = int(no_str)
        
        # Extract element name from "項目名" column
        element_name = (row.get("項目名") or "").strip()
        
        if not element_name:
            # No element name - use placeholder
            element_name = "(未記載)"
        
        # Create annotation object
        annotation = MDAnnotation(
            number=annotation_number,
            element_name=element_name,
            section=section_name,
        )
        annotations.append(annotation)
    
    return annotations


def parse_md_annotations_by_section(
    md_file_path: Path,
    section_filter: str | None = None,
) -> dict[str, list[MDAnnotation]]:
    """Parse MD annotations and return as a dictionary keyed by section name.
    
    This is a convenience function for accessing annotations by section.
    
    Args:
        md_file_path: Path to MD design specification file
        section_filter: Optional section name filter (e.g., "検索条件エリア")
    
    Returns:
        Dictionary mapping section names to lists of annotations
    """
    metadata_list = parse_md_annotations(md_file_path)
    
    result: dict[str, list[MDAnnotation]] = {}
    
    for metadata in metadata_list:
        # Apply section filter if specified
        if section_filter and metadata.section_name != section_filter:
            continue
        
        result[metadata.section_name] = metadata.annotations
    
    return result


def get_annotation_count(md_file_path: Path) -> dict[str, int]:
    """Get annotation counts per section in an MD file.
    
    Args:
        md_file_path: Path to MD design specification file
    
    Returns:
        Dictionary mapping section names to annotation counts
    """
    metadata_list = parse_md_annotations(md_file_path)
    
    return {
        metadata.section_name: len(metadata.annotations)
        for metadata in metadata_list
    }


def find_annotation_by_element_name(
    md_file_path: Path,
    element_name: str,
    section_name: str | None = None,
) -> MDAnnotation | None:
    """Find an annotation by element name.
    
    Args:
        md_file_path: Path to MD design specification file
        element_name: Element name to search for (e.g., "業者", "ドライバーCD")
        section_name: Optional section name to narrow search
    
    Returns:
        MDAnnotation object if found, None otherwise
    """
    metadata_list = parse_md_annotations(md_file_path)
    
    for metadata in metadata_list:
        # Apply section filter if specified
        if section_name and metadata.section_name != section_name:
            continue
        
        # Search for element name in annotations
        for annotation in metadata.annotations:
            if annotation.element_name == element_name:
                return annotation
    
    return None
