"""画面項目一覧 (Screen item list) writer — section-aware, 18-column sheet.

Template has 3 full-width (A:CO) section divider rows at rows 6, 12, 60.
Each divider is followed by pre-allocated data rows matching POC screen counts.
Section labels go into divider rows; data rows always have section=None.
"""
from __future__ import annotations

from openpyxl.utils.cell import column_index_from_string

from models.sheets import ItemEntry, ItemList

from ._table_section_helper import clear_placeholder_rows, SEED_ROWS
from ..merge_safe_writer import insert_rows_safe
from ..named_range_resolver import resolve
from ..row_writer import write_row
from ..template_loader import WorkbookContext

# v7.1 column positions (93-col wide layout)
ITEM_COLS = {
    "section": "A",           # A:D — section label (first row of block)
    "no": "E",                # E:G
    "item_name": "H",         # H:P
    "grid": "Q",              # Q:T
    "db_table": "U",          # U:AL — wide
    "db_col": "AM",           # AM:AS
    "component_type": "AT",   # AT:BA
    "data_type": "BB",        # BB:BG
    "length": "BH",           # BH:BI
    "decimal": "BJ",          # BJ:BK
    "required_search": "BL",  # BL
    "required_insert": "BM",  # BM
    "required_update": "BN",  # BN
    "required_delete": "BO",  # BO
    "io": "BP",               # BP:BQ
    "default_value": "BR",    # BR:BU
    "display_format": "BV",   # BV:CA
    "remarks": "CB",          # CB:CO
}

_FULL_WIDTH_MIN_COL = 90  # A:CO merged rows (cols 1-93, detect at ≥90)


def _extract(entry: ItemEntry) -> dict:
    return {
        "section": entry.section,
        "no": entry.no,
        "item_name": entry.item_name,
        "grid": entry.grid,
        "db_table": entry.db_table,
        "db_col": entry.db_col,
        "component_type": entry.component_type,
        "data_type": entry.data_type,
        "length": entry.length,
        "decimal": entry.decimal,
        "required_search": entry.required_search,
        "required_insert": entry.required_insert,
        "required_update": entry.required_update,
        "required_delete": entry.required_delete,
        "io": entry.io,
        "default_value": entry.default_value,
        "display_format": entry.display_format,
        "remarks": entry.remarks,
    }


def _find_full_width_dividers(ws) -> list[int]:
    """Find full-width section divider rows (A:CO merged) sorted ascending."""
    return sorted(
        m.min_row for m in ws.merged_cells.ranges
        if m.min_col == 1 and m.max_col >= _FULL_WIDTH_MIN_COL
    )


def _group_by_section(entries: list[ItemEntry]) -> list[tuple[str, list[ItemEntry]]]:
    sections: list[tuple[str, list[ItemEntry]]] = []
    last = None
    for e in entries:
        sec = e.section or ""
        if sec != last:
            sections.append((sec, []))
            last = sec
        sections[-1][1].append(e)
    return sections


def write_item_list(ctx: WorkbookContext, item_list: ItemList) -> None:
    """Write item_list entries to 画面項目一覧 via NR_ITEM_LIST_TABLE_START.

    Section labels are written to full-width divider rows (A:CO merged).
    Data rows always have section=None to avoid duplicating the divider label.
    The 区分 column is merged for all rows within each section.
    """
    sheet_name, start_coord = resolve(ctx.nr_index, "NR_ITEM_LIST_TABLE_START")
    ws = ctx.wb[sheet_name]
    start_row = int("".join(c for c in start_coord if c.isdigit()))

    entries = item_list.entries
    if not entries:
        clear_placeholder_rows(ws, start_row, list(ITEM_COLS.values()))
        return

    # Full-width divider rows: [row6, row12, row60, ...]
    dividers = _find_full_width_dividers(ws)
    sections = _group_by_section(entries)

    for sec_idx, (sec_name, sec_entries) in enumerate(sections):
        # Determine data_start and available rows for this section
        if sec_idx == 0:
            data_start = start_row
        elif sec_idx < len(dividers):
            data_start = dividers[sec_idx] + 1
        else:
            # More sections than dividers: continue from last position
            data_start = _prev_section_end + 1  # type: ignore[name-defined]

        if sec_idx + 1 < len(dividers):
            data_end = dividers[sec_idx + 1] - 1
        else:
            data_end = ws.max_row

        available = max(1, data_end - data_start + 1)
        needed = len(sec_entries)

        # Write section name to divider row (section 0's divider already has template label)
        if sec_idx > 0 and sec_idx < len(dividers):
            divider_cell = ws.cell(dividers[sec_idx], 1)
            if divider_cell.__class__.__name__ != "MergedCell":
                divider_cell.value = sec_name

        # Insert extra rows when data overflows template allocation
        if needed > available:
            extra = needed - available
            insert_rows_safe(ws, data_start + available, extra)
            ctx.added_rows[sheet_name] = ctx.added_rows.get(sheet_name, 0) + extra
            # Shift all future dividers down
            dividers = [d + extra if d >= data_start + available else d for d in dividers]

        # Clear any unused template rows to prevent placeholder leaks
        if needed < available:
            clear_placeholder_rows(
                ws, data_start + needed, list(ITEM_COLS.values()),
                n_rows=available - needed,
            )

        # Write entries — section field always None (divider row shows the label)
        for j, entry in enumerate(sec_entries):
            row_values = _extract(entry)
            row_values["section"] = None
            col_values = {
                column_index_from_string(ITEM_COLS[field]): value
                for field, value in row_values.items()
                if field in ITEM_COLS
            }
            row = data_start + j
            # Clone styles from start_row for rows beyond the 3 seed placeholder rows
            tmpl = start_row if row >= start_row + SEED_ROWS else None
            write_row(ws, row, col_values, template_row=tmpl, max_col=93)

        # Merge the 区分 column (section column A:D) for all rows in this section
        if needed > 1:
            section_col_start = column_index_from_string(ITEM_COLS["section"])
            section_col_end = section_col_start + 3  # A:D is 4 columns (1:4)
            # Unmerge any existing merges in this range first
            for mr in list(ws.merged_cells.ranges):
                if (mr.min_row >= data_start and mr.max_row <= data_start + needed - 1 and
                    mr.min_col >= section_col_start and mr.max_col <= section_col_end):
                    try:
                        ws.unmerge_cells(str(mr))
                    except Exception:  # noqa: BLE001
                        pass
            # Now merge the section column
            try:
                ws.merge_cells(
                    start_row=data_start,
                    start_column=section_col_start,
                    end_row=data_start + needed - 1,
                    end_column=section_col_end
                )
                # Write section name to the merged cell
                ws.cell(row=data_start, column=section_col_start).value = sec_name
            except Exception:  # noqa: BLE001
                pass  # Merge may fail if already merged

        _prev_section_end = data_start + needed - 1  # noqa: F841 — used as fallback above
