"""項目移送一覧 (Item Transfer List / DTO mapping) writer."""
from __future__ import annotations

from models.sheets import Transfer, TransferEntry

from ._table_section_helper import write_table_section
from ..template_loader import WorkbookContext

# v7.1 column positions
TRANSFER_COLS = {
    "no": "A",              # A:C
    "dto_info": "D",        # D:L
    "dto_phys_name": "M",   # M:T
    "data_type": "U",       # U:AB
    "db_table": "AC",       # AC:AJ
    "db_col": "AK",         # AK:AV
    "screen_item": "AW",    # AW:BD
    "display": "BE",        # BE:BT
    "remarks": "BU",        # BU:CG
}


def _extract(entry: TransferEntry) -> dict:
    return {
        "no": entry.no,
        "dto_info": entry.dto_info,
        "dto_phys_name": entry.dto_phys_name,
        "data_type": entry.data_type,
        "db_table": entry.db_table,
        "db_col": entry.db_col,
        "screen_item": entry.screen_item,
        "display": entry.display,
        "remarks": entry.remarks,
    }


def write_transfer(ctx: WorkbookContext, transfer: Transfer) -> None:
    write_table_section(
        ctx=ctx,
        nr_name="NR_TRANSFER_TABLE_START",
        entries=transfer.entries,
        col_map=TRANSFER_COLS,
        value_extractor=_extract,
        max_col=85,
    )
