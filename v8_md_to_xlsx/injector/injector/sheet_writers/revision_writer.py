"""Revision history (改訂履歴) writer — uses table_section_helper for empty-safe writes."""
from __future__ import annotations

from models.sheets import Revision, RevisionEntry

from ._table_section_helper import write_table_section
from ..template_loader import WorkbookContext

# Column starts from schema § 改訂履歴
REVISION_COLS = {
    "ver": "A",           # A:C
    "target_sheet": "D",  # D:I
    "change_note": "J",   # J:AF
    "date": "AG",         # AG:AK
    "author": "AL",       # AL:AO
}


def _extract(entry: RevisionEntry) -> dict:
    return {
        "ver": entry.ver,
        "target_sheet": entry.target_sheet,
        "change_note": entry.change_note,
        "date": entry.date,
        "author": entry.author,
    }


def write_revision(ctx: WorkbookContext, revision: Revision) -> None:
    """Write revision entries to NR_REVISION_TABLE_START.

    Empty entries → clears placeholder rows. Non-empty → writes with overflow.
    """
    write_table_section(
        ctx=ctx,
        nr_name="NR_REVISION_TABLE_START",
        entries=revision.entries,
        col_map=REVISION_COLS,
        value_extractor=_extract,
        max_col=45,
    )
