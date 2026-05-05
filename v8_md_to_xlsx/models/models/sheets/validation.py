"""Validation spec (バリデーション仕様) model."""
from __future__ import annotations

from ..common import StrictBase
from ..enums import MessageSeverity, ValidationKind


class ValidationEntry(StrictBase):
    """One validation rule row, grouped by trigger section."""
    section: str | None = None  # 初期表示 | 検索ボタン | 登録ボタン | etc.
    no: int
    kind: ValidationKind
    check_summary: str
    check_detail: str
    message_severity: MessageSeverity
    message_id: str | None = None  # E001, W002, I003
    remarks: str | None = None


class Validation(StrictBase):
    entries: list[ValidationEntry] = []
