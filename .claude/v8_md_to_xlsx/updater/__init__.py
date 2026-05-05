"""MD File Updater Module.

This module provides functionality to update MD design specification files
to synchronize annotations with POC screenshots (ground truth).
"""

from .md_file_updater import (
    MDFileUpdater,
    UpdateResult,
    UpdateAction,
    update_md_file,
    create_backup,
)

from .validation_reporter import (
    ValidationReporter,
    ValidationReport,
    ValidationStatus,
    ValidationIssue,
    DiffReport,
    validate_update,
    generate_validation_report_file,
)

__all__ = [
    "MDFileUpdater",
    "UpdateResult",
    "UpdateAction",
    "update_md_file",
    "create_backup",
    "ValidationReporter",
    "ValidationReport",
    "ValidationStatus",
    "ValidationIssue",
    "DiffReport",
    "validate_update",
    "generate_validation_report_file",
]
