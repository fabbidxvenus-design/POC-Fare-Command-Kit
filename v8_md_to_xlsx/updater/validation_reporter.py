"""Validation and Reporting for MD-POC Annotation Synchronization.

This module implements validation and reporting functionality to verify that
MD files have been successfully synchronized with POC screenshots.

**Validates: Requirements 2.1, 2.2, 2.3, 3.1, 3.2, 3.3**

The validation and reporting system:
1. Re-parses updated MD files to extract current annotations
2. Verifies annotations now match POC annotations
3. Generates diff reports showing before/after changes
4. Flags any unresolved mismatches for manual review
5. Verifies markdown syntax is valid after updates
"""

from __future__ import annotations

import difflib
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import List, Optional, Tuple

from ..capturer.poc_annotation_extractor import POCAnnotationMetadata
from ..matcher.annotation_matcher import AnnotationMatcher, MatchingResult, MatchType
from ..parser.md_annotation_parser import MDAnnotationMetadata, parse_md_annotations
from ..updater.md_file_updater import UpdateResult, UpdateAction


class ValidationStatus(Enum):
    """Status of validation check."""
    PASSED = "passed"  # Validation passed
    FAILED = "failed"  # Validation failed
    WARNING = "warning"  # Validation passed with warnings


@dataclass
class ValidationIssue:
    """Represents a validation issue found during verification.
    
    Attributes:
        severity: Severity level (error, warning, info)
        message: Description of the issue
        section_id: Section identifier where issue was found
        annotation_number: Annotation number related to the issue (if applicable)
        element_name: Element name related to the issue (if applicable)
    """
    severity: str  # "error", "warning", "info"
    message: str
    section_id: str
    annotation_number: Optional[int] = None
    element_name: Optional[str] = None
    
    def __repr__(self) -> str:
        return f"[{self.severity.upper()}] {self.section_id}: {self.message}"


@dataclass
class DiffReport:
    """Represents a diff report showing changes made to an MD file.
    
    Attributes:
        md_file_path: Path to the MD file
        section_id: Section identifier
        before_content: Content before update
        after_content: Content after update
        unified_diff: Unified diff format showing changes
        changes_summary: Summary of changes made
    """
    md_file_path: Path
    section_id: str
    before_content: str
    after_content: str
    unified_diff: str
    changes_summary: List[str]
    
    def __repr__(self) -> str:
        return f"DiffReport({self.md_file_path.name}, section={self.section_id}, changes={len(self.changes_summary)})"


@dataclass
class ValidationReport:
    """Complete validation report for MD-POC synchronization.
    
    Attributes:
        md_file_path: Path to the MD file that was validated
        validation_time: Timestamp of validation
        status: Overall validation status
        issues: List of validation issues found
        diff_reports: List of diff reports for each section
        matching_results: List of matching results after update
        unresolved_mismatches: Count of unresolved mismatches
        markdown_valid: Whether markdown syntax is valid
    """
    md_file_path: Path
    validation_time: datetime
    status: ValidationStatus
    issues: List[ValidationIssue] = field(default_factory=list)
    diff_reports: List[DiffReport] = field(default_factory=list)
    matching_results: List[MatchingResult] = field(default_factory=list)
    unresolved_mismatches: int = 0
    markdown_valid: bool = True
    
    def __repr__(self) -> str:
        return (
            f"ValidationReport({self.status.value}, "
            f"issues={len(self.issues)}, "
            f"unresolved={self.unresolved_mismatches}, "
            f"markdown_valid={self.markdown_valid})"
        )
    
    def to_text(self) -> str:
        """Generate a human-readable text report.
        
        Returns:
            Formatted text report
        """
        lines = []
        lines.append("=" * 80)
        lines.append("MD-POC Annotation Synchronization Validation Report")
        lines.append("=" * 80)
        lines.append(f"File: {self.md_file_path}")
        lines.append(f"Validation Time: {self.validation_time.strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"Status: {self.status.value.upper()}")
        lines.append("")
        
        # Summary
        lines.append("Summary:")
        lines.append(f"  - Total Issues: {len(self.issues)}")
        lines.append(f"  - Unresolved Mismatches: {self.unresolved_mismatches}")
        lines.append(f"  - Markdown Valid: {'Yes' if self.markdown_valid else 'No'}")
        lines.append("")
        
        # Issues
        if self.issues:
            lines.append("Issues Found:")
            for issue in self.issues:
                lines.append(f"  {issue}")
            lines.append("")
        
        # Matching Results
        if self.matching_results:
            lines.append("Matching Results:")
            for result in self.matching_results:
                lines.append(f"  Section {result.section_id}:")
                lines.append(f"    - Exact Matches: {result.exact_matches}")
                lines.append(f"    - Mismatches: {result.mismatches}")
                lines.append(f"    - Missing in MD: {result.missing_in_md}")
                lines.append(f"    - Extra in MD: {result.extra_in_md}")
                lines.append(f"    - Ambiguous: {result.ambiguous_matches}")
                lines.append(f"    - Synchronized: {'Yes' if result.is_synchronized else 'No'}")
            lines.append("")
        
        # Diff Reports
        if self.diff_reports:
            lines.append("Changes Made:")
            for diff_report in self.diff_reports:
                lines.append(f"  Section {diff_report.section_id}:")
                for change in diff_report.changes_summary:
                    lines.append(f"    - {change}")
            lines.append("")
        
        lines.append("=" * 80)
        
        return "\n".join(lines)


class ValidationReporter:
    """Main class for validation and reporting of MD-POC synchronization.
    
    This class implements the validation and reporting logic:
    1. Re-parses updated MD files
    2. Verifies annotations match POC
    3. Generates diff reports
    4. Flags unresolved mismatches
    5. Validates markdown syntax
    """
    
    def __init__(self):
        """Initialize the validation reporter."""
        self.matcher = AnnotationMatcher()
    
    def validate_update(
        self,
        md_file_path: Path,
        poc_metadata: POCAnnotationMetadata,
        update_result: UpdateResult,
        backup_content: Optional[str] = None
    ) -> ValidationReport:
        """Validate an MD file update and generate a report.
        
        Args:
            md_file_path: Path to the updated MD file
            poc_metadata: POC annotation metadata (ground truth)
            update_result: Result from the update operation
            backup_content: Original content before update (for diff generation)
        
        Returns:
            ValidationReport containing validation results
        """
        validation_time = datetime.now()
        issues: List[ValidationIssue] = []
        diff_reports: List[DiffReport] = []
        matching_results: List[MatchingResult] = []
        
        # Step 1: Re-parse updated MD file
        try:
            md_metadata_list = parse_md_annotations(md_file_path)
            # Find the metadata for the specific section
            md_metadata = None
            for metadata in md_metadata_list:
                if metadata.section_id == poc_metadata.section_id:
                    md_metadata = metadata
                    break
            
            if md_metadata is None:
                issues.append(ValidationIssue(
                    severity="error",
                    message=f"Section {poc_metadata.section_id} not found in updated MD file",
                    section_id=update_result.section_id
                ))
                return ValidationReport(
                    md_file_path=md_file_path,
                    validation_time=validation_time,
                    status=ValidationStatus.FAILED,
                    issues=issues,
                    markdown_valid=False
                )
        except Exception as e:
            issues.append(ValidationIssue(
                severity="error",
                message=f"Failed to parse updated MD file: {e}",
                section_id=update_result.section_id
            ))
            return ValidationReport(
                md_file_path=md_file_path,
                validation_time=validation_time,
                status=ValidationStatus.FAILED,
                issues=issues,
                markdown_valid=False
            )
        
        # Step 2: Verify annotations now match POC
        matching_result = self.matcher.match_annotations(poc_metadata, md_metadata)
        matching_results.append(matching_result)
        
        # Check for unresolved mismatches
        unresolved_mismatches = 0
        for match in matching_result.matches:
            if match.match_type == MatchType.MISMATCH:
                unresolved_mismatches += 1
                issues.append(ValidationIssue(
                    severity="error",
                    message=f"Unresolved mismatch: POC annotation {match.poc_annotation.number} vs MD annotation {match.md_annotation.number}",
                    section_id=matching_result.section_id,
                    annotation_number=match.poc_annotation.number if match.poc_annotation else None,
                    element_name=match.poc_annotation.element_name if match.poc_annotation else None
                ))
            elif match.match_type == MatchType.MISSING_IN_MD:
                unresolved_mismatches += 1
                issues.append(ValidationIssue(
                    severity="error",
                    message=f"Missing annotation: POC has annotation {match.poc_annotation.number} for '{match.poc_annotation.element_name}' but MD does not",
                    section_id=matching_result.section_id,
                    annotation_number=match.poc_annotation.number if match.poc_annotation else None,
                    element_name=match.poc_annotation.element_name if match.poc_annotation else None
                ))
            elif match.match_type == MatchType.EXTRA_IN_MD:
                issues.append(ValidationIssue(
                    severity="warning",
                    message=f"Extra annotation: MD has annotation {match.md_annotation.number} for '{match.md_annotation.element_name}' but POC does not",
                    section_id=matching_result.section_id,
                    annotation_number=match.md_annotation.number if match.md_annotation else None,
                    element_name=match.md_annotation.element_name if match.md_annotation else None
                ))
            elif match.match_type == MatchType.AMBIGUOUS:
                issues.append(ValidationIssue(
                    severity="warning",
                    message=f"Ambiguous match for annotation {match.poc_annotation.number}: {match.notes}",
                    section_id=matching_result.section_id,
                    annotation_number=match.poc_annotation.number if match.poc_annotation else None,
                    element_name=match.poc_annotation.element_name if match.poc_annotation else None
                ))
        
        # Step 3: Generate diff report
        if backup_content:
            try:
                with open(md_file_path, "r", encoding="utf-8") as f:
                    after_content = f.read()
                
                diff_report = self._generate_diff_report(
                    md_file_path,
                    update_result.section_id,
                    backup_content,
                    after_content,
                    update_result.actions
                )
                diff_reports.append(diff_report)
            except Exception as e:
                issues.append(ValidationIssue(
                    severity="warning",
                    message=f"Failed to generate diff report: {e}",
                    section_id=update_result.section_id
                ))
        
        # Step 4: Validate markdown syntax
        markdown_valid = self._validate_markdown_syntax(md_file_path)
        if not markdown_valid:
            issues.append(ValidationIssue(
                severity="error",
                message="Markdown syntax is invalid after update",
                section_id=update_result.section_id
            ))
        
        # Determine overall status
        has_errors = any(issue.severity == "error" for issue in issues)
        has_warnings = any(issue.severity == "warning" for issue in issues)
        
        if has_errors:
            status = ValidationStatus.FAILED
        elif has_warnings:
            status = ValidationStatus.WARNING
        else:
            status = ValidationStatus.PASSED
        
        return ValidationReport(
            md_file_path=md_file_path,
            validation_time=validation_time,
            status=status,
            issues=issues,
            diff_reports=diff_reports,
            matching_results=matching_results,
            unresolved_mismatches=unresolved_mismatches,
            markdown_valid=markdown_valid
        )
    
    def _generate_diff_report(
        self,
        md_file_path: Path,
        section_id: str,
        before_content: str,
        after_content: str,
        actions: List[Tuple[UpdateAction, str]]
    ) -> DiffReport:
        """Generate a diff report showing changes made.
        
        Args:
            md_file_path: Path to the MD file
            section_id: Section identifier
            before_content: Content before update
            after_content: Content after update
            actions: List of update actions performed
        
        Returns:
            DiffReport containing diff information
        """
        # Generate unified diff
        before_lines = before_content.splitlines(keepends=True)
        after_lines = after_content.splitlines(keepends=True)
        
        unified_diff = "".join(difflib.unified_diff(
            before_lines,
            after_lines,
            fromfile=f"{md_file_path.name} (before)",
            tofile=f"{md_file_path.name} (after)",
            lineterm=""
        ))
        
        # Generate changes summary from actions
        changes_summary = []
        for action, description in actions:
            if action != UpdateAction.NO_CHANGE:
                changes_summary.append(f"{action.value}: {description}")
        
        return DiffReport(
            md_file_path=md_file_path,
            section_id=section_id,
            before_content=before_content,
            after_content=after_content,
            unified_diff=unified_diff,
            changes_summary=changes_summary
        )
    
    def _validate_markdown_syntax(self, md_file_path: Path) -> bool:
        """Validate markdown syntax of an MD file.
        
        Args:
            md_file_path: Path to the MD file
        
        Returns:
            True if markdown syntax is valid, False otherwise
        """
        try:
            with open(md_file_path, "r", encoding="utf-8") as f:
                content = f.read()
            
            # Basic markdown syntax checks
            # 1. Check for balanced table pipes
            lines = content.splitlines()
            for i, line in enumerate(lines):
                stripped = line.strip()
                if "|" in stripped:
                    # Count pipes - should be at least 2 for a valid table row
                    pipe_count = stripped.count("|")
                    if pipe_count < 2:
                        # Single pipe is invalid for a table row
                        return False
            
            # 2. Check for valid table structure (header, separator, data)
            in_table = False
            table_start = -1
            for i, line in enumerate(lines):
                stripped = line.strip()
                if stripped.startswith("|") and "|" in stripped[1:]:
                    if not in_table:
                        in_table = True
                        table_start = i
                    elif in_table and i == table_start + 1:
                        # Second line should be separator (|---|---| or | --- | --- |)
                        # Allow spaces around dashes
                        cells = [cell.strip() for cell in stripped.split("|")[1:-1]]
                        for cell in cells:
                            # Each cell should be dashes with optional colons
                            if not all(c in "-: \t" for c in cell):
                                return False
                elif in_table and stripped and not stripped.startswith("|"):
                    # End of table
                    in_table = False
            
            # If we got here, basic syntax is valid
            return True
            
        except Exception:
            return False
    
    def validate_multiple_updates(
        self,
        updates: List[Tuple[Path, POCAnnotationMetadata, UpdateResult, Optional[str]]]
    ) -> List[ValidationReport]:
        """Validate multiple MD file updates.
        
        Args:
            updates: List of tuples (md_file_path, poc_metadata, update_result, backup_content)
        
        Returns:
            List of ValidationReport objects
        """
        reports = []
        for md_file_path, poc_metadata, update_result, backup_content in updates:
            report = self.validate_update(
                md_file_path,
                poc_metadata,
                update_result,
                backup_content
            )
            reports.append(report)
        return reports


# Convenience functions

def validate_update(
    md_file_path: Path,
    poc_metadata: POCAnnotationMetadata,
    update_result: UpdateResult,
    backup_content: Optional[str] = None
) -> ValidationReport:
    """Validate an MD file update and generate a report.
    
    Convenience function that creates a reporter and performs validation.
    
    Args:
        md_file_path: Path to the updated MD file
        poc_metadata: POC annotation metadata (ground truth)
        update_result: Result from the update operation
        backup_content: Original content before update (for diff generation)
    
    Returns:
        ValidationReport containing validation results
    """
    reporter = ValidationReporter()
    return reporter.validate_update(
        md_file_path,
        poc_metadata,
        update_result,
        backup_content
    )


def generate_validation_report_file(
    report: ValidationReport,
    output_path: Path
) -> None:
    """Write a validation report to a file.
    
    Args:
        report: ValidationReport to write
        output_path: Path to output file
    """
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(report.to_text())
        
        # Add detailed diff reports
        if report.diff_reports:
            f.write("\n\n")
            f.write("=" * 80)
            f.write("\nDetailed Diff Reports\n")
            f.write("=" * 80)
            f.write("\n\n")
            
            for diff_report in report.diff_reports:
                f.write(f"Section: {diff_report.section_id}\n")
                f.write("-" * 80)
                f.write("\n")
                f.write(diff_report.unified_diff)
                f.write("\n\n")
