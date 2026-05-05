"""Cover page (表紙) model."""
from __future__ import annotations

from ..common import StrictBase


class Cover(StrictBase):
    """Document cover page metadata (portrait orientation).

    Fields mirror schema.sheets.表紙.static_cells.
    """
    project_name: str
    phase: str
    screen_name_jp: str
    document_no: str
    version: str
