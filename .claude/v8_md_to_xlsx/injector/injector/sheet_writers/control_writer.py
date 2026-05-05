"""項目制御仕様 (Item Control Spec) writer."""
from __future__ import annotations

from models.sheets import Control, ControlItem

from ._table_section_helper import write_table_section
from ..template_loader import WorkbookContext

# v7.1 column positions
CONTROL_COLS = {
    "section": "A",      # A:D
    "no": "E",           # E:G
    "item_name": "H",    # H:R
    "edit_mode": "S",    # S:V (was 編集モード — v7.1 label is 編集)
    "search_mode": "W",  # W:Z (was 検索モード — v7.1 label is 表示条件)
    "add_mode": "AA",    # AA:AD (other column, ・・・ label)
    "remarks": "AE",     # AE:BE
}


def _extract(item: ControlItem) -> dict:
    return {
        "section": item.section,
        "no": item.no,
        "item_name": item.item_name,
        "edit_mode": item.edit_mode,
        "search_mode": item.search_mode,
        "add_mode": item.add_mode,
        "remarks": item.remarks,
    }


def write_control(ctx: WorkbookContext, control: Control) -> None:
    write_table_section(
        ctx=ctx,
        nr_name="NR_CONTROL_TABLE_START",
        entries=control.entries,
        col_map=CONTROL_COLS,
        value_extractor=_extract,
        max_col=57,
        dedup_section_field="section",
        section_merge_end_col="D",  # Merge A:D for section column
    )
