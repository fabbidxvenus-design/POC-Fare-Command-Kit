"""Item transfer list (項目移送一覧) — DTO to DB mapping."""
from __future__ import annotations

from ..common import StrictBase
from ..enums import DataType


class TransferEntry(StrictBase):
    no: int
    dto_info: str
    dto_phys_name: str
    data_type: DataType
    db_table: str | None = None
    db_col: str | None = None
    screen_item: str | None = None
    display: str | None = None  # Component ID (e.g., textInputNinuCd, frontsystem2)
    remarks: str | None = None


class Transfer(StrictBase):
    entries: list[TransferEntry] = []
