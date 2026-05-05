"""Scrub sample data from existing sheets — writes 3-row placeholder seed blocks.

Strategy: do NOT delete rows (would shift merges). Instead, rewrite values:
- First N_SEED rows from data_start_row: write `{{field_N}}` placeholders
- Remaining rows: set value to None (merges intact, cells visually empty)

Layouts updated for v7.1 reference format (wider column spread, 8 sheets).
"""
from __future__ import annotations

from openpyxl.worksheet.worksheet import Worksheet

N_SEED_ROWS = 3

# v7.1 layouts per data-bearing sheet (schema version 3.0)
SHEET_LAYOUTS: dict[str, dict] = {
    "改訂履歴": {
        "data_start_row": 5,
        "cols": {"A": "ver", "D": "target_sheet", "J": "change_note",
                 "AG": "date", "AL": "author"},
    },
    "画面項目一覧": {
        # Row 6 is section label (merged A:CO). Data starts row 7.
        "data_start_row": 7,
        "cols": {
            "A": "section",    # A:D merged — section label (row 1 of block)
            "E": "no",         # E:G
            "H": "item_name",  # H:P
            "Q": "grid",       # Q:T
            "U": "db_table",   # U:AL — wide
            "AM": "db_col",    # AM:AS
            "AT": "comp_type", # AT:BA
            "BB": "data_type", # BB:BG
            "BH": "length",    # BH:BI
            "BJ": "decimal",   # BJ:BK
            "BL": "req_search",
            "BM": "req_insert",
            "BN": "req_update",
            "BO": "req_delete",
            "BQ": "io",        # BQ:BR
            "BS": "default_val",  # BS:BV
            "BW": "display_fmt",  # BW:CB
            "CC": "remarks",   # CC:CO
        },
    },
    "項目制御仕様": {
        # Rows 6-7 are two-level section labels. Data starts row 8.
        "data_start_row": 8,
        "cols": {
            "A": "section",    # A:D
            "E": "no",         # E:G
            "H": "item_name",  # H:R
            "S": "edit_mode",  # S:V
            "W": "display_cond",  # W:Z
            "AA": "other",     # AA:AD
            "AE": "remarks",   # AE:BE
        },
    },
    "項目移送一覧": {
        "data_start_row": 7,
        "cols": {
            "A": "no",             # A:C
            "D": "dto_info",       # D:L
            "M": "dto_phys_name",  # M:T
            "U": "data_type",      # U:AB
            "AC": "db_table",      # AC:AJ
            "AK": "db_col",        # AK:AV
            "AW": "screen_item",   # AW:BD
            "BE": "display",       # BE:BT
            "BU": "remarks",       # BU:CG
        },
    },
    "イベント一覧": {
        "data_start_row": 6,
        "cols": {
            "A": "no",              # A:D
            "E": "event_kind",      # E:I
            "J": "event_name",      # J:R
            "S": "event_detail",    # S:AB
            "AC": "navigation",     # AC:AF
            "AG": "partial_update", # AG:AI
            "AJ": "reload",         # AJ:AP
            "AQ": "remarks",        # AQ:BO
        },
    },
    "バリデーション仕様": {
        # Row 6 is section label ("入力チェック" etc.). Data starts row 7.
        "data_start_row": 7,
        "cols": {
            "A": "no",             # A:F
            "G": "kind",           # G:J
            "K": "check_summary",  # K:T
            "U": "check_detail",   # U:AH
            "AI": "severity",      # AI:AL
            "AM": "message_id",    # AM:AT
            "AU": "remarks",       # AU:BI
        },
    },
}


def _writable(ws: Worksheet, coord: str) -> bool:
    """True if the cell is not a MergedCell stub (writable top-left cell)."""
    cell = ws[coord]
    return cell.__class__.__name__ != "MergedCell"


def scrub_sheet(ws: Worksheet, layout: dict, max_sample_row: int = 95) -> None:
    """Clear sample data + write 3 placeholder rows starting at data_start_row.

    max_sample_row=95 to handle v7.1's larger sheets (89 rows for 画面項目一覧).
    """
    start = layout["data_start_row"]
    cols: dict[str, str] = layout["cols"]

    # Clear values from data_start_row through max_sample_row (merges preserved)
    for row_idx in range(start, max_sample_row + 1):
        for col_letter in cols:
            coord = f"{col_letter}{row_idx}"
            if _writable(ws, coord):
                ws[coord] = None

    # Write N_SEED_ROWS placeholder rows
    for seed_idx in range(N_SEED_ROWS):
        row_idx = start + seed_idx
        for col_letter, semantic in cols.items():
            coord = f"{col_letter}{row_idx}"
            if not _writable(ws, coord):
                continue
            # First seed row of 画面項目一覧 / 項目制御仕様 / バリデーション仕様 gets
            # a section label in col A (if semantic == "section" or "section_or_no")
            if semantic in ("section", "section_or_no") and seed_idx == 0:
                ws[coord] = "{{section_label}}"
            elif semantic in ("section", "section_or_no"):
                ws[coord] = None
            else:
                ws[coord] = f"{{{{{semantic}_{seed_idx + 1}}}}}"


def scrub_all_data_sheets(wb) -> list[str]:
    """Scrub every data-bearing sheet. Returns list of scrubbed sheet names."""
    scrubbed: list[str] = []
    for sheet_name, layout in SHEET_LAYOUTS.items():
        if sheet_name not in wb.sheetnames:
            continue
        scrub_sheet(wb[sheet_name], layout)
        scrubbed.append(sheet_name)
    return scrubbed
