"""Item control spec (項目制御仕様) model."""
from __future__ import annotations

from ..common import StrictBase
from ..enums import DisplayMark


class ControlItem(StrictBase):
    """Display control per mode for a single item."""
    section: str | None = None
    no: int
    item_name: str
    edit_mode: DisplayMark | None = None  # 〇/×/△/-
    search_mode: DisplayMark | None = None
    add_mode: DisplayMark | None = None
    remarks: str | None = None  # Mandatory explanation of 編集 reason


class Control(StrictBase):
    entries: list[ControlItem] = []
