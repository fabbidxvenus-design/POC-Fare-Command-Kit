"""Write common header rows 1-2 across ALL 8 sheets (v7.1 layout).

v3.0 column positions (from v7.1 reference TokuisakiMaster):
- Row 1: K/Q/AE/AO/AV/BB (labels at E/O/AA/AK/AR/AZ stay in template)
- Row 2: K/Q/AE/AO/AV/BB (labels at E/O/AA/AK/AR/AZ stay in template)

The writer ONLY updates value cells — label cells (E/O/AA/AK/AR/AZ) are
left untouched since they're part of the template structure.
"""
from __future__ import annotations

from openpyxl.workbook.workbook import Workbook

from models.common import CommonHeader

# v7.1 column positions for common header VALUES (not labels)
HEADER_LAYOUT_ROW_1 = {
    "K": "system_name",    # E1=システム label
    "Q": "phase",          # O1=工程 label
    "AE": "category",      # AA1=分類 label
    "AO": "author",        # AK1=作成者 label
    "AV": "created_date",  # AR1=作成日 label
    "BB": "version",       # AZ1=Ver label
}
HEADER_LAYOUT_ROW_2 = {
    "K": "subsystem_name",       # E2=サブシステム label
    "Q": "screen_name_jp",       # O2=名称 label
    "AE": "screen_name_physical",  # AA2=物理名 label
    "AO": "updater",             # AK2=更新者 label
    "AV": "updated_date",        # AR2=更新日 label
    "BB": "screen_id",           # AZ2=ID label
}


def write_common_header(wb: Workbook, header: CommonHeader) -> None:
    """Write the same row 1-2 metadata on every sheet in the workbook.

    Only writes VALUE cells — label cells are preserved from template.
    Uses explicit cell.value assignment (openpyxl quirk: constructor skips None).
    """
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        for col, field_name in HEADER_LAYOUT_ROW_1.items():
            value = getattr(header, field_name, None)
            coord = f"{col}1"
            if ws[coord].__class__.__name__ != "MergedCell":
                ws[coord].value = value
        for col, field_name in HEADER_LAYOUT_ROW_2.items():
            value = getattr(header, field_name, None)
            coord = f"{col}2"
            if ws[coord].__class__.__name__ != "MergedCell":
                ws[coord].value = value
