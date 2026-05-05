"""Event list (イベント一覧) model."""
from __future__ import annotations

from ..common import StrictBase
from ..enums import DisplayMark, EventType


class EventEntry(StrictBase):
    no: int
    event_kind: EventType
    event_name: str
    event_detail: str
    navigation: DisplayMark | None = None  # 画面遷移
    partial_update: DisplayMark | None = None  # 画面部分更新
    reload: DisplayMark | None = None  # 画面リロード
    remarks: str | None = None


class Events(StrictBase):
    entries: list[EventEntry] = []
