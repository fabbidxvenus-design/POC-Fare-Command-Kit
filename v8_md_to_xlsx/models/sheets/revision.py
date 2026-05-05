"""Revision history (改訂履歴) model."""
from __future__ import annotations

from ..common import StrictBase


class RevisionEntry(StrictBase):
    ver: str  # "1.00"
    target_sheet: str  # "全シート" or sheet name
    change_note: str
    date: str  # YYYY/MM/DD
    author: str


class Revision(StrictBase):
    entries: list[RevisionEntry] = []
