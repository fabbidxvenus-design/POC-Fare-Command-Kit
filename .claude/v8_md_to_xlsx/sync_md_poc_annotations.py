#!/usr/bin/env python3
"""MD-POC Annotation Synchronization Script.

This script synchronizes MD design specification files with POC screenshots,
ensuring that annotation numbering and positions in MD files match the
corresponding POC screenshot annotations (ground truth).

**Validates: Requirements 2.1, 2.2, 2.3, 3.1, 3.2, 3.3**

Usage:
    # Sync all affected files
    python sync_md_poc_annotations.py --all
    
    # Sync specific file
    python sync_md_poc_annotations.py --md-file design-specs/DriverMaster-基本設計_v2.md
    
    # Dry-run mode (preview changes without modifying files)
    python sync_md_poc_annotations.py --all --dry-run
    
    # Verbose logging
    python sync_md_poc_annotations.py --all --verbose
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Handle both module and script execution
try:
    from .capturer.poc_annotation_extractor import (
        POCAnnotationExtractor,
        POCAnnotationMetadata,
    )
    from .parser.md_annotation_parser import (
        parse_md_annotations,
        MDAnnotationMetadata,
    )
    from .matcher.annotation_matcher import (
        AnnotationMatcher,
        MatchingResult,
    )
    from .updater.md_file_updater import (
        MDFileUpdater,
        UpdateResult,
    )
    from .updater.validation_reporter import (
        ValidationReporter,
        ValidationReport,
        ValidationStatus,
    )
except ImportError:
    # Running as script, not as module
    from capturer.poc_annotation_extractor import (
        POCAnnotationExtractor,
        POCAnnotationMetadata,
    )
    from parser.md_annotation_parser import (
        parse_md_annotations,
        MDAnnotationMetadata,
    )
    from matcher.annotation_matcher import (
        AnnotationMatcher,
        MatchingResult,
    )
    from updater.md_file_updater import (
        MDFileUpdater,
        UpdateResult,
    )
    from updater.validation_reporter import (
        ValidationReporter,
        ValidationReport,
        ValidationStatus,
    )


# Affected files mapping: MD file -> POC directory
AFFECTED_FILES = {
    "DriverMaster-基本設計_v2.md": "DriverMaster",
    "TokuisakiMaster-基本設計_v2.md": "TokuisakiMaster",
    "InvoiceRegistration-基本設計_v2.md": "InvoiceRegistration",
    "InvoiceTableRegistration-基本設計_v2.md": "InvoiceTableRegistration",
    "KeyboardInvoiceRegistration-基本設計_v2.md": "KeyboardInvoiceRegistration",
    "OkurijoHaisyaEdit-基本設計_v2.md": "OkurijoHaisyaEdit",
}


class SyncOrchestrator:
    """Main orchestrator for MD-POC annotation synchronization.
    
    This class integrates all components:
    1. POC annotation extraction
    2. MD annotation parsing
    3. Annotation matching
    4. MD file updating
    5. Validation and reporting
    """
    
    def __init__(
        self,
        design_specs_dir: Path,
        poc_root_dir: Path,
        dry_run: bool = False,
        create_backups: bool = True,
        verbose: bool = False
    ):
        """Initialize the sync orchestrator.
        
        Args:
            design_specs_dir: Directory containing MD design spec files
            poc_root_dir: Root directory containing POC screenshots
            dry_run: If True, preview changes without modifying files
            create_backups: If True, create backups before modifying files
            verbose: If True, enable verbose logging
        """
        self.design_specs_dir = design_specs_dir
        self.poc_root_dir = poc_root_dir
        self.dry_run = dry_run
        self.create_backups = create_backups
        self.verbose = verbose
        
        # Initialize components
        self.poc_extractor = POCAnnotationExtractor()
        self.matcher = AnnotationMatcher()
        self.updater = MDFileUpdater(create_backups=create_backups)
        self.validator = ValidationReporter()
        
        # Setup logging
        self._setup_logging()
        
        self.logger = logging.getLogger(__name__)
    
    def _setup_logging(self):
        """Setup logging configuration."""
        level = logging.DEBUG if self.verbose else logging.INFO
        
        logging.basicConfig(
            level=level,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
    
    def sync_all_files(self) -> Dict[str, List[ValidationReport]]:
        """Synchronize all affected MD files with POC screenshots.
        
        Returns:
            Dictionary mapping MD file names to validation reports
        """
        self.logger.info("Starting synchronization of all affected files")
        self.logger.info(f"Design specs directory: {self.design_specs_dir}")
        self.logger.info(f"POC root directory: {self.poc_root_dir}")
        self.logger.info(f"Dry-run mode: {self.dry_run}")
        
        all_reports: Dict[str, List[ValidationReport]] = {}
        
        for md_filename, poc_screen_name in AFFECTED_FILES.items():
            self.logger.info(f"\n{'=' * 80}")
            self.logger.info(f"Processing: {md_filename}")
            self.logger.info(f"{'=' * 80}")
            
            md_file_path = self.design_specs_dir / md_filename
            poc_dir = self.poc_root_dir / poc_screen_name
            
            try:
                reports = self.sync_file(md_file_path, poc_dir)
                all_reports[md_filename] = reports
                
                # Print summary for this file
                self._print_file_summary(md_filename, reports)
                
            except Exception as e:
                self.logger.error(f"Failed to sync {md_filename}: {e}", exc_info=True)
                all_reports[md_filename] = []
        
        # Print overall summary
        self._print_overall_summary(all_reports)
        
        return all_reports
    
    def sync_file(
        self,
        md_file_path: Path,
        poc_dir: Path
    ) -> List[ValidationReport]:
        """Synchronize a single MD file with POC screenshots.
        
        Args:
            md_file_path: Path to MD design spec file
            poc_dir: Directory containing POC screenshots for this screen
        
        Returns:
            List of validation reports (one per section)
        """
        self.logger.info(f"Syncing MD file: {md_file_path}")
        self.logger.info(f"POC directory: {poc_dir}")
        
        # Validate inputs
        if not md_file_path.exists():
            self.logger.error(f"MD file not found: {md_file_path}")
            return []
        
        if not poc_dir.exists():
            self.logger.error(f"POC directory not found: {poc_dir}")
            return []
        
        # Step 1: Extract POC annotations
        self.logger.info("Step 1: Extracting POC annotations...")
        poc_metadata_list = self.poc_extractor.extract_from_directory(poc_dir)
        self.logger.info(f"Found {len(poc_metadata_list)} POC screenshots")
        
        if not poc_metadata_list:
            self.logger.warning("No POC annotations found")
            return []
        
        # Step 2: Parse MD annotations
        self.logger.info("Step 2: Parsing MD annotations...")
        md_metadata_list = parse_md_annotations(md_file_path)
        self.logger.info(f"Found {len(md_metadata_list)} MD sections")
        
        if not md_metadata_list:
            self.logger.warning("No MD annotations found")
            return []
        
        # Step 3: Match annotations
        self.logger.info("Step 3: Matching annotations...")
        matching_results = self.matcher.match_multiple_sections(
            poc_metadata_list,
            md_metadata_list
        )
        
        # Print matching summary
        for result in matching_results:
            self.logger.info(f"  Section {result.section_id}:")
            self.logger.info(f"    - Exact matches: {result.exact_matches}")
            self.logger.info(f"    - Mismatches: {result.mismatches}")
            self.logger.info(f"    - Missing in MD: {result.missing_in_md}")
            self.logger.info(f"    - Extra in MD: {result.extra_in_md}")
            self.logger.info(f"    - Synchronized: {result.is_synchronized}")
        
        # Step 4: Update MD file (if not dry-run)
        validation_reports: List[ValidationReport] = []
        
        if self.dry_run:
            self.logger.info("\n[DRY-RUN MODE] Skipping file updates")
            self._print_dry_run_preview(matching_results)
        else:
            self.logger.info("Step 4: Updating MD file...")
            
            # Read original content for diff generation
            with open(md_file_path, "r", encoding="utf-8") as f:
                original_content = f.read()
            
            # Update each section
            for matching_result in matching_results:
                # Find corresponding MD metadata
                md_metadata = None
                for md_meta in md_metadata_list:
                    if md_meta.section_id == matching_result.section_id:
                        md_metadata = md_meta
                        break
                
                if not md_metadata:
                    self.logger.warning(f"MD metadata not found for section {matching_result.section_id}")
                    continue
                
                # Find corresponding POC metadata
                poc_metadata = None
                for poc_meta in poc_metadata_list:
                    if poc_meta.section_id == matching_result.section_id:
                        poc_metadata = poc_meta
                        break
                
                if not poc_metadata:
                    self.logger.warning(f"POC metadata not found for section {matching_result.section_id}")
                    continue
                
                # Perform update
                self.logger.info(f"  Updating section {matching_result.section_id}...")
                update_result = self.updater.update_from_matching_result(
                    md_file_path,
                    matching_result,
                    md_metadata
                )
                
                if update_result.success:
                    self.logger.info(f"    ✓ Update successful ({len(update_result.actions)} actions)")
                    for action, description in update_result.actions:
                        self.logger.debug(f"      - {action.value}: {description}")
                else:
                    self.logger.error(f"    ✗ Update failed: {update_result.error_message}")
                
                # Step 5: Validate update
                self.logger.info(f"  Validating section {matching_result.section_id}...")
                validation_report = self.validator.validate_update(
                    md_file_path,
                    poc_metadata,
                    update_result,
                    original_content
                )
                validation_reports.append(validation_report)
                
                if validation_report.status == ValidationStatus.PASSED:
                    self.logger.info(f"    ✓ Validation passed")
                elif validation_report.status == ValidationStatus.WARNING:
                    self.logger.warning(f"    ⚠ Validation passed with warnings")
                else:
                    self.logger.error(f"    ✗ Validation failed")
                
                # Print validation issues
                if validation_report.issues:
                    for issue in validation_report.issues:
                        if issue.severity == "error":
                            self.logger.error(f"      {issue}")
                        elif issue.severity == "warning":
                            self.logger.warning(f"      {issue}")
                        else:
                            self.logger.info(f"      {issue}")
        
        return validation_reports
    
    def _print_dry_run_preview(self, matching_results: List[MatchingResult]):
        """Print a preview of changes that would be made in dry-run mode.
        
        Args:
            matching_results: List of matching results
        """
        print("\n" + "=" * 80)
        print("DRY-RUN PREVIEW: Changes that would be made")
        print("=" * 80)
        
        for result in matching_results:
            print(f"\nSection {result.section_id}:")
            
            if result.is_synchronized:
                print("  ✓ Already synchronized - no changes needed")
                continue
            
            for match in result.matches:
                if match.match_type.value == "mismatch":
                    print(f"  • UPDATE: Annotation {match.md_annotation.number} → {match.poc_annotation.number} for '{match.md_annotation.element_name}'")
                elif match.match_type.value == "missing_in_md":
                    print(f"  • ADD: Annotation {match.poc_annotation.number} for '{match.poc_annotation.element_name}'")
                elif match.match_type.value == "extra_in_md":
                    print(f"  • REMOVE: Annotation {match.md_annotation.number} for '{match.md_annotation.element_name}'")
                elif match.match_type.value == "ambiguous":
                    print(f"  • WARNING: Ambiguous match for '{match.poc_annotation.element_name}' - manual review needed")
        
        print("\n" + "=" * 80)
        print("To apply these changes, run without --dry-run flag")
        print("=" * 80)
    
    def _print_file_summary(self, md_filename: str, reports: List[ValidationReport]):
        """Print summary for a single file.
        
        Args:
            md_filename: MD file name
            reports: List of validation reports
        """
        print(f"\n{'=' * 80}")
        print(f"Summary for {md_filename}")
        print(f"{'=' * 80}")
        
        if not reports:
            print("No validation reports generated")
            return
        
        total_issues = sum(len(r.issues) for r in reports)
        total_unresolved = sum(r.unresolved_mismatches for r in reports)
        
        passed = sum(1 for r in reports if r.status == ValidationStatus.PASSED)
        warnings = sum(1 for r in reports if r.status == ValidationStatus.WARNING)
        failed = sum(1 for r in reports if r.status == ValidationStatus.FAILED)
        
        print(f"Sections processed: {len(reports)}")
        print(f"  - Passed: {passed}")
        print(f"  - Warnings: {warnings}")
        print(f"  - Failed: {failed}")
        print(f"Total issues: {total_issues}")
        print(f"Unresolved mismatches: {total_unresolved}")
    
    def _print_overall_summary(self, all_reports: Dict[str, List[ValidationReport]]):
        """Print overall summary for all files.
        
        Args:
            all_reports: Dictionary mapping file names to validation reports
        """
        print("\n" + "=" * 80)
        print("OVERALL SUMMARY")
        print("=" * 80)
        
        total_files = len(all_reports)
        total_sections = sum(len(reports) for reports in all_reports.values())
        total_issues = sum(
            sum(len(r.issues) for r in reports)
            for reports in all_reports.values()
        )
        total_unresolved = sum(
            sum(r.unresolved_mismatches for r in reports)
            for reports in all_reports.values()
        )
        
        print(f"Files processed: {total_files}")
        print(f"Sections processed: {total_sections}")
        print(f"Total issues: {total_issues}")
        print(f"Unresolved mismatches: {total_unresolved}")
        
        # Per-file status
        print("\nPer-file status:")
        for md_filename, reports in all_reports.items():
            if not reports:
                status = "❌ FAILED"
            else:
                failed = sum(1 for r in reports if r.status == ValidationStatus.FAILED)
                warnings = sum(1 for r in reports if r.status == ValidationStatus.WARNING)
                
                if failed > 0:
                    status = "❌ FAILED"
                elif warnings > 0:
                    status = "⚠️  WARNING"
                else:
                    status = "✅ PASSED"
            
            print(f"  {status} - {md_filename}")
        
        print("=" * 80)


def main():
    """Main entry point for the synchronization script."""
    parser = argparse.ArgumentParser(
        description="Synchronize MD design spec annotations with POC screenshots",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Sync all affected files
  python sync_md_poc_annotations.py --all
  
  # Sync specific file
  python sync_md_poc_annotations.py --md-file design-specs/DriverMaster-基本設計_v2.md
  
  # Dry-run mode (preview changes)
  python sync_md_poc_annotations.py --all --dry-run
  
  # Verbose logging
  python sync_md_poc_annotations.py --all --verbose
        """
    )
    
    # Input options
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        "--all",
        action="store_true",
        help="Sync all affected MD files"
    )
    input_group.add_argument(
        "--md-file",
        type=Path,
        help="Path to specific MD file to sync"
    )
    
    # Directory options
    parser.add_argument(
        "--design-specs-dir",
        type=Path,
        default=Path("design-specs"),
        help="Directory containing MD design spec files (default: design-specs)"
    )
    parser.add_argument(
        "--poc-root-dir",
        type=Path,
        default=Path("screens-v8/POC"),
        help="Root directory containing POC screenshots (default: screens-v8/POC)"
    )
    
    # Behavior options
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview changes without modifying files"
    )
    parser.add_argument(
        "--no-backup",
        action="store_true",
        help="Do not create backup files before modification"
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose logging"
    )
    
    args = parser.parse_args()
    
    # Initialize orchestrator
    orchestrator = SyncOrchestrator(
        design_specs_dir=args.design_specs_dir,
        poc_root_dir=args.poc_root_dir,
        dry_run=args.dry_run,
        create_backups=not args.no_backup,
        verbose=args.verbose
    )
    
    # Execute synchronization
    try:
        if args.all:
            # Sync all affected files
            all_reports = orchestrator.sync_all_files()
            
            # Determine exit code based on results
            has_failures = any(
                any(r.status == ValidationStatus.FAILED for r in reports)
                for reports in all_reports.values()
            )
            
            sys.exit(1 if has_failures else 0)
        
        else:
            # Sync specific file
            md_file_path = args.md_file
            
            # Find corresponding POC directory
            md_filename = md_file_path.name
            poc_screen_name = AFFECTED_FILES.get(md_filename)
            
            if not poc_screen_name:
                print(f"Error: {md_filename} is not in the list of affected files")
                print(f"Affected files: {', '.join(AFFECTED_FILES.keys())}")
                sys.exit(1)
            
            poc_dir = args.poc_root_dir / poc_screen_name
            
            reports = orchestrator.sync_file(md_file_path, poc_dir)
            
            # Print summary
            orchestrator._print_file_summary(md_filename, reports)
            
            # Determine exit code
            has_failures = any(r.status == ValidationStatus.FAILED for r in reports)
            sys.exit(1 if has_failures else 0)
    
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        sys.exit(130)
    except Exception as e:
        print(f"\nFatal error: {e}", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
