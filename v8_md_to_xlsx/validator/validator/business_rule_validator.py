"""Business rules from template-schema.json validation_rules blocks.

Implements a subset of the 17 rules initially (the ERROR-severity ones);
WARNING / INFO rules are added incrementally as samples surface them.
"""
from __future__ import annotations

import re

from models import Document

from .validation_report import Issue

_SQL_ID_PATTERN = re.compile(r"^SQL-\d+$")
_MSG_ID_PATTERN = re.compile(r"^[EWI]\d{3,4}$")
_CAMELCASE_PATTERN = re.compile(r"^[a-z][a-zA-Z0-9]*$")


def check_v_item_001_item_name_required(doc: Document) -> list[Issue]:
    """V-ITEM-001 ERROR: 画面項目名 must not be empty."""
    issues: list[Issue] = []
    for i, e in enumerate(doc.item_list.entries):
        if not e.item_name or not e.item_name.strip():
            issues.append(Issue(
                id="V-ITEM-001",
                severity="ERROR",
                sheet="画面項目一覧",
                field_path=f"item_list.entries[{i}].item_name",
                message="画面項目名が空",
                repair_hint="Set a non-empty item_name",
            ))
    return issues


def check_v_item_010_prop_name_unique_per_section(doc: Document) -> list[Issue]:
    """V-ITEM-010 WARNING: データベース項目 duplicate within same section.

    Downgraded to WARNING because TDC patterns legitimately reuse bind fields
    like `cdNm` across multiple DropDownList / CAutoCompleteComboBox entries
    that point to different CodeMgr categories. The item_name disambiguates.
    Only flag if BOTH db_col AND item_name match (true duplicate).
    """
    issues: list[Issue] = []
    seen: dict[tuple[str, str, str], int] = {}
    for i, e in enumerate(doc.item_list.entries):
        if not e.db_col or e.db_col == "-":
            continue
        key = (e.section or "", e.db_col, e.item_name)
        if key in seen:
            prev = seen[key]
            issues.append(Issue(
                id="V-ITEM-010",
                severity="WARNING",
                sheet="画面項目一覧",
                field_path=f"item_list.entries[{i}].db_col",
                message=(
                    f"同セクション内でプロパティ名+項目名重複: "
                    f"'{e.db_col}' / '{e.item_name}' (also at entry {prev})"
                ),
                repair_hint="Merge rows or disambiguate item_name",
            ))
        else:
            seen[key] = i
    return issues


def check_v_item_009_prop_name_camelcase(doc: Document) -> list[Issue]:
    """V-ITEM-009 WARNING: データベース項目 must be camelCase."""
    issues: list[Issue] = []
    for i, e in enumerate(doc.item_list.entries):
        if not e.db_col or e.db_col == "-":
            continue
        if not _CAMELCASE_PATTERN.match(e.db_col):
            issues.append(Issue(
                id="V-ITEM-009",
                severity="WARNING",
                sheet="画面項目一覧",
                field_path=f"item_list.entries[{i}].db_col",
                message=f"プロパティ名 '{e.db_col}' はcamelCaseであること",
                repair_hint="Use camelCase: first char lowercase, no underscores",
            ))
    return issues


def check_v_val_001_message_id_format(doc: Document) -> list[Issue]:
    """V-VAL-001 WARNING: バリデーション仕様 メッセージID must match E/W/I+digits."""
    issues: list[Issue] = []
    for i, v in enumerate(doc.validation.entries):
        if v.message_id and not _MSG_ID_PATTERN.match(v.message_id):
            issues.append(Issue(
                id="V-VAL-001",
                severity="WARNING",
                sheet="バリデーション仕様",
                field_path=f"validation.entries[{i}].message_id",
                message=f"Message ID '{v.message_id}' format invalid (expected E001/W002/I003)",
                repair_hint="Use format: prefix (E|W|I) + 3-4 digits",
            ))
    return issues


def check_v_val_002_error_has_id(doc: Document) -> list[Issue]:
    """V-VAL-002 ERROR: Error-severity validation must have message_id."""
    issues: list[Issue] = []
    for i, v in enumerate(doc.validation.entries):
        if v.message_severity == "Error" and not v.message_id:
            issues.append(Issue(
                id="V-VAL-002",
                severity="ERROR",
                sheet="バリデーション仕様",
                field_path=f"validation.entries[{i}].message_id",
                message="Error validation must have message ID",
                repair_hint="Assign an E-prefix message ID (e.g., E001)",
            ))
    return issues


def check_v_sql_001_sql_id_unique(doc: Document) -> list[Issue]:
    """V-SQL-001 ERROR: SQL-ID must be unique + match SQL-\\d+ format."""
    issues: list[Issue] = []
    seen: dict[str, int] = {}
    for i, s in enumerate(doc.sql.entries):
        if not _SQL_ID_PATTERN.match(s.sql_id):
            issues.append(Issue(
                id="V-SQL-001",
                severity="WARNING",
                sheet="SQL定義",
                field_path=f"sql.entries[{i}].sql_id",
                message=f"SQL-ID '{s.sql_id}' format invalid (expected SQL-NNN)",
                repair_hint="Use format: SQL-001, SQL-002, ...",
            ))
        if s.sql_id in seen:
            prev = seen[s.sql_id]
            issues.append(Issue(
                id="V-SQL-001",
                severity="ERROR",
                sheet="SQL定義",
                field_path=f"sql.entries[{i}].sql_id",
                message=f"SQL-ID '{s.sql_id}' duplicate (also at entry {prev})",
                repair_hint="Assign unique IDs to each SQL definition",
            ))
        else:
            seen[s.sql_id] = i
    return issues


def run_all(doc: Document) -> list[Issue]:
    """Run all business rules and return flat issue list."""
    issues: list[Issue] = []
    issues.extend(check_v_item_001_item_name_required(doc))
    issues.extend(check_v_item_010_prop_name_unique_per_section(doc))
    issues.extend(check_v_item_009_prop_name_camelcase(doc))
    issues.extend(check_v_val_001_message_id_format(doc))
    issues.extend(check_v_val_002_error_has_id(doc))
    issues.extend(check_v_sql_001_sql_id_unique(doc))
    return issues
