"""Japanese-language linter — catches 全角 digits in numeric fields + trim issues."""
from __future__ import annotations

import re

from models import Document

from .validation_report import Issue

# Full-width ASCII digit pattern (for detection)
_ZENKAKU_DIGIT_PATTERN = re.compile(r"[０-９]")


def _has_zenkaku_digit(text: str | None) -> bool:
    if not text:
        return False
    return bool(_ZENKAKU_DIGIT_PATTERN.search(text))


def check_zenkaku_digits(doc: Document) -> list[Issue]:
    """JP-LINT-01: full-width digits in fields that must be half-width."""
    issues: list[Issue] = []

    # Check screen_id — must be half-width
    if _has_zenkaku_digit(doc.header.screen_id):
        issues.append(Issue(
            id="JP-LINT-01",
            severity="WARNING",
            sheet="表紙",
            field_path="header.screen_id",
            message=f"screen_id contains full-width digits: {doc.header.screen_id}",
            repair_hint="Run normalize_text on input to convert ０-９ → 0-9",
        ))

    # Check message IDs
    for i, v in enumerate(doc.validation.entries):
        if v.message_id and _has_zenkaku_digit(v.message_id):
            issues.append(Issue(
                id="JP-LINT-01",
                severity="WARNING",
                sheet="バリデーション仕様",
                field_path=f"validation.entries[{i}].message_id",
                message=f"message_id '{v.message_id}' has full-width digits",
                repair_hint="Normalize ０-９ → 0-9",
            ))

    # Check SQL IDs
    for i, s in enumerate(doc.sql.entries):
        if _has_zenkaku_digit(s.sql_id):
            issues.append(Issue(
                id="JP-LINT-01",
                severity="WARNING",
                sheet="SQL定義",
                field_path=f"sql.entries[{i}].sql_id",
                message=f"sql_id '{s.sql_id}' has full-width digits",
                repair_hint="Normalize ０-９ → 0-9",
            ))

    return issues


def check_trailing_whitespace(doc: Document) -> list[Issue]:
    """JP-LINT-02 INFO: trailing whitespace in label fields."""
    issues: list[Issue] = []
    for i, e in enumerate(doc.item_list.entries):
        if e.item_name and e.item_name != e.item_name.strip():
            issues.append(Issue(
                id="JP-LINT-02",
                severity="INFO",
                sheet="画面項目一覧",
                field_path=f"item_list.entries[{i}].item_name",
                message=f"item_name has leading/trailing whitespace: {e.item_name!r}",
                repair_hint="Strip whitespace from label fields",
            ))
    return issues


def run_all(doc: Document) -> list[Issue]:
    """Run all JP linter rules."""
    issues: list[Issue] = []
    issues.extend(check_zenkaku_digits(doc))
    issues.extend(check_trailing_whitespace(doc))
    return issues
