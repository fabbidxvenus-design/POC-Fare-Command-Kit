"""MD File Updater: Synchronize MD annotations with POC screenshots.

This module implements the MD file update logic that synchronizes MD annotations
to match POC annotations based on matching results from the annotation matcher.

**Validates: Requirements 2.1, 2.2, 2.3, 3.1, 3.2, 3.3**

The updater:
1. Updates mismatched annotation numbers to match POC
2. Adds missing annotations as new table rows
3. Removes extra annotations (or flags for manual review)
4. Preserves all non-annotation content (text, formatting, structure)
5. Preserves markdown table formatting (column alignment, syntax)
6. Creates backups before modification
"""

from __future__ import annotations

import re
import shutil
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import List, Optional, Tuple

from ..matcher.annotation_matcher import MatchingResult, MatchType, AnnotationMatch
from ..parser.md_annotation_parser import MDAnnotationMetadata
from ..parser.section_extractor import find_subsections
from ..parser.table_parser import parse_md_tables


class UpdateAction(Enum):
    """Type of update action performed."""
    UPDATE_NUMBER = "update_number"  # Update annotation number
    ADD_ROW = "add_row"  # Add new table row for missing annotation
    REMOVE_ROW = "remove_row"  # Remove table row for extra annotation
    NO_CHANGE = "no_change"  # No change needed


@dataclass
class UpdateResult:
    """Result of MD file update operation.
    
    Attributes:
        md_file_path: Path to the MD file that was updated
        backup_path: Path to the backup file created
        section_id: Section identifier that was updated
        actions: List of update actions performed
        success: Whether the update was successful
        error_message: Error message if update failed
    """
    md_file_path: Path
    backup_path: Optional[Path]
    section_id: str
    actions: List[Tuple[UpdateAction, str]]  # (action, description)
    success: bool
    error_message: Optional[str] = None
    
    def __repr__(self) -> str:
        status = "SUCCESS" if self.success else "FAILED"
        return (
            f"UpdateResult({status}, section={self.section_id}, "
            f"actions={len(self.actions)}, backup={self.backup_path})"
        )


class MDFileUpdater:
    """Main class for updating MD files to synchronize with POC annotations.
    
    This class implements the MD file update logic:
    1. Creates backup of original MD file
    2. Reads MD file content
    3. Locates the section to update
    4. Updates annotation numbers, adds missing rows, removes extra rows
    5. Preserves all non-annotation content and formatting
    6. Writes updated content back to disk
    """
    
    def __init__(self, create_backups: bool = True):
        """Initialize the MD file updater.
        
        Args:
            create_backups: Whether to create backup files before modification
        """
        self.create_backups = create_backups
    
    def update_from_matching_result(
        self,
        md_file_path: Path,
        matching_result: MatchingResult,
        md_metadata: MDAnnotationMetadata
    ) -> UpdateResult:
        """Update MD file based on annotation matching result.
        
        Args:
            md_file_path: Path to MD file to update
            matching_result: Result from annotation matcher
            md_metadata: MD annotation metadata for the section
        
        Returns:
            UpdateResult containing update details and status
        """
        if not md_file_path.exists():
            return UpdateResult(
                md_file_path=md_file_path,
                backup_path=None,
                section_id=matching_result.section_id,
                actions=[],
                success=False,
                error_message=f"MD file not found: {md_file_path}"
            )
        
        # Create backup if enabled
        backup_path = None
        if self.create_backups:
            try:
                backup_path = create_backup(md_file_path)
            except Exception as e:
                return UpdateResult(
                    md_file_path=md_file_path,
                    backup_path=None,
                    section_id=matching_result.section_id,
                    actions=[],
                    success=False,
                    error_message=f"Failed to create backup: {e}"
                )
        
        # Read MD file content
        try:
            with open(md_file_path, "r", encoding="utf-8") as f:
                lines = [line.rstrip("\n\r") for line in f]
        except Exception as e:
            return UpdateResult(
                md_file_path=md_file_path,
                backup_path=backup_path,
                section_id=matching_result.section_id,
                actions=[],
                success=False,
                error_message=f"Failed to read MD file: {e}"
            )
        
        # Update the section
        try:
            updated_lines, actions = self._update_section(
                lines,
                md_metadata,
                matching_result
            )
        except Exception as e:
            return UpdateResult(
                md_file_path=md_file_path,
                backup_path=backup_path,
                section_id=matching_result.section_id,
                actions=[],
                success=False,
                error_message=f"Failed to update section: {e}"
            )
        
        # Write updated content back to disk
        try:
            with open(md_file_path, "w", encoding="utf-8", newline="\n") as f:
                for line in updated_lines:
                    f.write(line + "\n")
        except Exception as e:
            return UpdateResult(
                md_file_path=md_file_path,
                backup_path=backup_path,
                section_id=matching_result.section_id,
                actions=actions,
                success=False,
                error_message=f"Failed to write MD file: {e}"
            )
        
        return UpdateResult(
            md_file_path=md_file_path,
            backup_path=backup_path,
            section_id=matching_result.section_id,
            actions=actions,
            success=True
        )
    
    def _update_section(
        self,
        lines: List[str],
        md_metadata: MDAnnotationMetadata,
        matching_result: MatchingResult
    ) -> Tuple[List[str], List[Tuple[UpdateAction, str]]]:
        """Update a specific section in the MD file.
        
        Args:
            lines: MD file content as list of lines
            md_metadata: MD annotation metadata for the section
            matching_result: Matching result from annotation matcher
        
        Returns:
            Tuple of (updated_lines, actions_performed)
        """
        actions: List[Tuple[UpdateAction, str]] = []
        
        # Find the subsection containing the table
        subsections = find_subsections(lines, "表示項目", subsection_level=4)
        
        # Find the subsection that matches our section
        section_title = None
        section_range = None
        
        for title, (start, end) in subsections.items():
            if md_metadata.section_id in title or md_metadata.section_name in title:
                section_title = title
                section_range = (start, end)
                break
        
        if not section_range:
            # Section not found - cannot update
            actions.append((
                UpdateAction.NO_CHANGE,
                f"Section {md_metadata.section_id} not found in MD file"
            ))
            return lines, actions
        
        start_idx, end_idx = section_range
        
        # Find the table within this section
        table_start, table_end = self._find_table_range(lines, start_idx, end_idx)
        
        if table_start is None or table_end is None:
            # No table found - cannot update
            actions.append((
                UpdateAction.NO_CHANGE,
                f"No table found in section {md_metadata.section_id}"
            ))
            return lines, actions
        
        # Extract table lines
        table_lines = lines[table_start:table_end]
        
        # Update the table based on matching results
        updated_table_lines, table_actions = self._update_table(
            table_lines,
            matching_result
        )
        
        actions.extend(table_actions)
        
        # Replace the table in the original lines
        updated_lines = (
            lines[:table_start] +
            updated_table_lines +
            lines[table_end:]
        )
        
        return updated_lines, actions
    
    def _find_table_range(
        self,
        lines: List[str],
        start_idx: int,
        end_idx: int
    ) -> Tuple[Optional[int], Optional[int]]:
        """Find the range of a markdown table within a section.
        
        Args:
            lines: MD file content as list of lines
            start_idx: Start index of section
            end_idx: End index of section
        
        Returns:
            Tuple of (table_start_idx, table_end_idx) or (None, None) if not found
        """
        table_start = None
        table_end = None
        
        for i in range(start_idx, end_idx):
            line = lines[i].lstrip()
            
            if line.startswith("|") and "|" in line[1:]:
                if table_start is None:
                    table_start = i
                table_end = i + 1
            elif table_start is not None and not line.startswith("|"):
                # End of table
                break
        
        return table_start, table_end
    
    def _update_table(
        self,
        table_lines: List[str],
        matching_result: MatchingResult
    ) -> Tuple[List[str], List[Tuple[UpdateAction, str]]]:
        """Update a markdown table based on matching results.
        
        Args:
            table_lines: Table lines from MD file
            matching_result: Matching result from annotation matcher
        
        Returns:
            Tuple of (updated_table_lines, actions_performed)
        """
        actions: List[Tuple[UpdateAction, str]] = []
        
        if not table_lines:
            return table_lines, actions
        
        # Parse the table to understand its structure
        # First line is header, second line is separator
        if len(table_lines) < 2:
            return table_lines, actions
        
        header_line = table_lines[0]
        separator_line = table_lines[1]
        data_lines = table_lines[2:] if len(table_lines) > 2 else []
        
        # Extract column headers
        headers = self._parse_table_row(header_line)
        
        # Find the "No." column index
        no_col_idx = None
        for i, header in enumerate(headers):
            if "No." in header or "No" in header:
                no_col_idx = i
                break
        
        if no_col_idx is None:
            # No "No." column found - cannot update
            actions.append((
                UpdateAction.NO_CHANGE,
                "No 'No.' column found in table"
            ))
            return table_lines, actions
        
        # Process each match and update the table
        updated_data_lines = []
        processed_md_annotations = set()
        
        for match in matching_result.matches:
            if match.match_type == MatchType.EXACT:
                # No change needed - keep the row as-is
                if match.md_annotation:
                    row_line = self._find_row_by_annotation_number(
                        data_lines,
                        match.md_annotation.number,
                        no_col_idx
                    )
                    if row_line:
                        updated_data_lines.append(row_line)
                        processed_md_annotations.add(match.md_annotation.number)
                        actions.append((
                            UpdateAction.NO_CHANGE,
                            f"Annotation {match.md_annotation.number} already matches POC"
                        ))
            
            elif match.match_type == MatchType.MISMATCH:
                # Update annotation number to match POC
                if match.md_annotation and match.poc_annotation:
                    row_line = self._find_row_by_annotation_number(
                        data_lines,
                        match.md_annotation.number,
                        no_col_idx
                    )
                    if row_line:
                        updated_row = self._update_row_annotation_number(
                            row_line,
                            match.poc_annotation.number,
                            no_col_idx
                        )
                        updated_data_lines.append(updated_row)
                        processed_md_annotations.add(match.md_annotation.number)
                        actions.append((
                            UpdateAction.UPDATE_NUMBER,
                            f"Updated annotation {match.md_annotation.number} → {match.poc_annotation.number} for '{match.md_annotation.element_name}'"
                        ))
            
            elif match.match_type == MatchType.MISSING_IN_MD:
                # Add new row for missing annotation
                if match.poc_annotation:
                    new_row = self._create_new_row(
                        headers,
                        match.poc_annotation.number,
                        match.poc_annotation.element_name,
                        no_col_idx
                    )
                    updated_data_lines.append(new_row)
                    actions.append((
                        UpdateAction.ADD_ROW,
                        f"Added annotation {match.poc_annotation.number} for '{match.poc_annotation.element_name}'"
                    ))
            
            elif match.match_type == MatchType.EXTRA_IN_MD:
                # Remove row for extra annotation (skip adding it to updated_data_lines)
                if match.md_annotation:
                    processed_md_annotations.add(match.md_annotation.number)
                    actions.append((
                        UpdateAction.REMOVE_ROW,
                        f"Removed extra annotation {match.md_annotation.number} for '{match.md_annotation.element_name}'"
                    ))
            
            elif match.match_type == MatchType.AMBIGUOUS:
                # For ambiguous matches, keep the row but flag it
                if match.md_annotation:
                    row_line = self._find_row_by_annotation_number(
                        data_lines,
                        match.md_annotation.number,
                        no_col_idx
                    )
                    if row_line:
                        updated_data_lines.append(row_line)
                        processed_md_annotations.add(match.md_annotation.number)
                        actions.append((
                            UpdateAction.NO_CHANGE,
                            f"Ambiguous match for annotation {match.md_annotation.number} - manual review needed"
                        ))
        
        # Sort updated data lines by annotation number
        updated_data_lines.sort(key=lambda line: self._extract_annotation_number(line, no_col_idx))
        
        # Reconstruct the table
        updated_table_lines = [header_line, separator_line] + updated_data_lines
        
        return updated_table_lines, actions
    
    def _parse_table_row(self, line: str) -> List[str]:
        """Parse a markdown table row into cells.
        
        Args:
            line: Table row line
        
        Returns:
            List of cell values
        """
        # Remove leading/trailing pipes and split by pipe
        line = line.strip()
        if line.startswith("|"):
            line = line[1:]
        if line.endswith("|"):
            line = line[:-1]
        
        cells = [cell.strip() for cell in line.split("|")]
        return cells
    
    def _find_row_by_annotation_number(
        self,
        data_lines: List[str],
        annotation_number: int,
        no_col_idx: int
    ) -> Optional[str]:
        """Find a table row by annotation number.
        
        Args:
            data_lines: List of table data rows
            annotation_number: Annotation number to find
            no_col_idx: Index of the "No." column
        
        Returns:
            The row line if found, None otherwise
        """
        for line in data_lines:
            cells = self._parse_table_row(line)
            if len(cells) > no_col_idx:
                no_value = cells[no_col_idx].strip()
                if no_value.isdigit() and int(no_value) == annotation_number:
                    return line
        return None
    
    def _extract_annotation_number(self, line: str, no_col_idx: int) -> int:
        """Extract annotation number from a table row.
        
        Args:
            line: Table row line
            no_col_idx: Index of the "No." column
        
        Returns:
            Annotation number (or 0 if not found)
        """
        cells = self._parse_table_row(line)
        if len(cells) > no_col_idx:
            no_value = cells[no_col_idx].strip()
            if no_value.isdigit():
                return int(no_value)
        return 0
    
    def _update_row_annotation_number(
        self,
        row_line: str,
        new_number: int,
        no_col_idx: int
    ) -> str:
        """Update the annotation number in a table row.
        
        Args:
            row_line: Original table row line
            new_number: New annotation number
            no_col_idx: Index of the "No." column
        
        Returns:
            Updated row line
        """
        cells = self._parse_table_row(row_line)
        
        if len(cells) > no_col_idx:
            cells[no_col_idx] = str(new_number)
        
        # Reconstruct the row with proper formatting
        return "| " + " | ".join(cells) + " |"
    
    def _create_new_row(
        self,
        headers: List[str],
        annotation_number: int,
        element_name: str,
        no_col_idx: int
    ) -> str:
        """Create a new table row for a missing annotation.
        
        Args:
            headers: Table column headers
            annotation_number: Annotation number
            element_name: Element name
            no_col_idx: Index of the "No." column
        
        Returns:
            New table row line
        """
        # Create cells with empty values
        cells = ["-"] * len(headers)
        
        # Set the annotation number
        cells[no_col_idx] = str(annotation_number)
        
        # Find the "項目名" column and set the element name
        for i, header in enumerate(headers):
            if "項目名" in header:
                cells[i] = element_name
                break
        
        # Reconstruct the row with proper formatting
        return "| " + " | ".join(cells) + " |"


# Convenience functions

def create_backup(md_file_path: Path) -> Path:
    """Create a backup of an MD file before modification.
    
    Args:
        md_file_path: Path to MD file
    
    Returns:
        Path to backup file
    
    Raises:
        IOError: If backup creation fails
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = md_file_path.with_suffix(f".backup_{timestamp}.md")
    
    shutil.copy2(md_file_path, backup_path)
    
    return backup_path


def update_md_file(
    md_file_path: Path,
    matching_result: MatchingResult,
    md_metadata: MDAnnotationMetadata,
    create_backup: bool = True
) -> UpdateResult:
    """Update an MD file to synchronize with POC annotations.
    
    Convenience function that creates an updater and performs the update.
    
    Args:
        md_file_path: Path to MD file to update
        matching_result: Result from annotation matcher
        md_metadata: MD annotation metadata for the section
        create_backup: Whether to create a backup before modification
    
    Returns:
        UpdateResult containing update details and status
    """
    updater = MDFileUpdater(create_backups=create_backup)
    return updater.update_from_matching_result(
        md_file_path,
        matching_result,
        md_metadata
    )
