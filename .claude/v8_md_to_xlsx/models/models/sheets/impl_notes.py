"""Implementation notes (実装ノート) model — extended sheet."""
from __future__ import annotations

from ..common import StrictBase
from ..enums import ImplCategory, ImplStatus


class ImplNoteEntry(StrictBase):
    no: int | None = None  # may be section label row
    category: ImplCategory
    topic: str
    content: str
    owner: str | None = None
    status: ImplStatus | None = None


class ImplNotes(StrictBase):
    entries: list[ImplNoteEntry] = []
