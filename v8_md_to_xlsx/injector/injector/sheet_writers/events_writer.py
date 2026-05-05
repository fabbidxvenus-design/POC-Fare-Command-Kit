"""イベント一覧 (Event list) writer — uses table_section_helper."""
from __future__ import annotations

from models.sheets import EventEntry, Events

from ._table_section_helper import write_table_section
from ..template_loader import WorkbookContext

# v7.1 column positions
EVENT_COLS = {
    "no": "A",              # A:D
    "event_kind": "E",      # E:I
    "event_name": "J",      # J:R
    "event_detail": "S",    # S:AB
    "navigation": "AC",     # AC:AF
    "partial_update": "AG", # AG:AI
    "reload": "AJ",         # AJ:AP
    "remarks": "AQ",        # AQ:BO
}


def _extract(entry: EventEntry) -> dict:
    return {
        "no": entry.no,
        "event_kind": entry.event_kind,
        "event_name": entry.event_name,
        "event_detail": entry.event_detail,
        "navigation": entry.navigation,
        "partial_update": entry.partial_update,
        "reload": entry.reload,
        "remarks": entry.remarks,
    }


def write_events(ctx: WorkbookContext, events: Events) -> None:
    write_table_section(
        ctx=ctx,
        nr_name="NR_EVENT_TABLE_START",
        entries=events.entries,
        col_map=EVENT_COLS,
        value_extractor=_extract,
        max_col=67,
    )
