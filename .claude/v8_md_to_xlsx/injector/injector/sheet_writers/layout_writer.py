"""画面レイアウト (Screen Layout) writer — S0 overview + S1+ per-section blocks.

v3.0 (v7.1 reference): writes S0 at rows 4-27 with 5 labeled blocks on right
side, then iterates item_list sections for S1+ blocks with mapping tables.

Screenshots are embedded by image_embedder AFTER this writer, using the
returned section_anchors map.
"""
from __future__ import annotations

from math import ceil
from unicodedata import east_asian_width

from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from models.sheets import ItemEntry, ItemList, Layout

from ..template_loader import WorkbookContext

# Column width + layout constants (matches v7.1)
COMPACT_WIDTH = 3.2
GAP_COL = "AT"
RIGHT_COL_START = 32   # AF
RIGHT_COL_END = 49     # AW
RIGHT_COL_INDENT = 33  # AG

# Per-section mapping table columns (AF name, AP type)
MAP_NAME_COL_START = 32   # AF
MAP_NAME_COL_END = 41     # AO
MAP_TYPE_COL_START = 42   # AP
MAP_TYPE_COL_END = 49     # AW

# Section title merge range (full width of S0 block)
TITLE_COL_START = 1
TITLE_COL_END = 50  # AX

# Styles
TITLE_FONT = Font(name="Meiryo UI", size=11, bold=True, color="1F4E79")
TITLE_FILL = PatternFill("solid", fgColor="D6E4F0")
LABEL_FONT = Font(name="Meiryo UI", size=9, bold=True)
BULLET_FONT = Font(name="Meiryo UI", size=9)
BULLET_ALIGN = Alignment(vertical="top", wrap_text=True)
MAP_HEADER_FILL = PatternFill("solid", fgColor="F2F2F2")
MAP_HEADER_FONT = Font(name="Meiryo UI", size=9, bold=True)
MAP_CELL_FONT = Font(name="Meiryo UI", size=9)
MAP_CELL_ALIGN = Alignment(vertical="center", wrap_text=True)

# S0 area rows 4-31, S1+ starts row 32 (Fix B: reserve space for S0 image + content)
S0_END_ROW = 31
S1_START_ROW = 32
SECTION_SPACER = 3  # blank rows between sections (Fix E: more breathing room)


def _visual_width(text: str) -> float:
    return sum(2.0 if east_asian_width(c) in ("F", "W") else 1.0 for c in text)


def _safe_merge(ws: Worksheet, row: int, start_col: int, end_col: int) -> None:
    for mr in list(ws.merged_cells.ranges):
        if mr.min_row <= row <= mr.max_row and mr.min_col <= end_col and mr.max_col >= start_col:
            ws.unmerge_cells(str(mr))
    try:
        ws.merge_cells(start_row=row, start_column=start_col,
                       end_row=row, end_column=end_col)
    except Exception:  # noqa: BLE001
        pass


def _set_column_widths(ws: Worksheet) -> None:
    for c in range(1, 61):
        ws.column_dimensions[get_column_letter(c)].width = COMPACT_WIDTH
    ws.column_dimensions[GAP_COL].width = 1.0


def _clear_all_content(ws: Worksheet) -> None:
    """Clear entire content area (rows 4 to end) across all columns.

    Removes leftover TokuisakiMaster sample data from template base.
    """
    max_col = ws.max_column
    max_row = ws.max_row
    for r in range(4, max_row + 1):
        for c in range(1, max_col + 1):
            cell = ws.cell(row=r, column=c)
            if cell.__class__.__name__ == "MergedCell":
                continue
            cell.value = None


# ─── S0 section (rows 4-27) ──────────────────────────────────────────────────

def _write_s0_title(ws: Worksheet) -> None:
    _safe_merge(ws, 4, 1, 31)
    cell = ws["A4"]
    cell.value = "■ S0: 画面全体レイアウト"
    cell.font = TITLE_FONT
    cell.fill = TITLE_FILL


def _write_label(ws: Worksheet, row: int, text: str) -> int:
    _safe_merge(ws, row, RIGHT_COL_START, RIGHT_COL_END)
    cell = ws.cell(row=row, column=RIGHT_COL_START, value=text)
    cell.font = LABEL_FONT
    ws.row_dimensions[row].height = 16
    return row + 1


def _write_bullet(ws: Worksheet, row: int, text: str, indent: bool = False) -> int:
    col = RIGHT_COL_INDENT if indent else RIGHT_COL_START
    _safe_merge(ws, row, col, RIGHT_COL_END)
    cell = ws.cell(row=row, column=col, value=text)
    cell.font = BULLET_FONT
    cell.alignment = BULLET_ALIGN
    avail_chars = (RIGHT_COL_END - col + 1) * COMPACT_WIDTH
    w = _visual_width(text)
    n_lines = max(1, ceil(w / avail_chars))
    ws.row_dimensions[row].height = max(15, 14 * n_lines)
    return row + 1


def _write_s0_blocks(ws: Worksheet, layout: Layout, screen_name_jp: str) -> int:
    """Write 5 S0 labeled blocks on right side. Returns final row used."""
    row = 5
    row = _write_label(ws, row, "■画面概要")
    if layout.screen_type and screen_name_jp:
        row = _write_bullet(ws, row, f"本画面は「{layout.screen_type}」カテゴリの{screen_name_jp}画面です。")
    if layout.purpose:
        row = _write_bullet(ws, row, layout.purpose)
    if layout.functions:
        row += 1  # blank separator before next block
        row = _write_label(ws, row, "■主な機能")
        for f in layout.functions[:8]:
            row = _write_bullet(ws, row, f"・{f}", indent=True)
    if layout.business_rules:
        row += 1  # blank separator before next block
        row = _write_label(ws, row, "■業務ルール")
        for rule in layout.business_rules[:6]:
            row = _write_bullet(ws, row, f"・{rule}", indent=True)
    if layout.screen_composition:
        row += 1  # blank separator before next block
        row = _write_label(ws, row, "■画面構成")
        for comp in layout.screen_composition:
            row = _write_bullet(ws, row, f"・{comp}", indent=True)
    if layout.screen_transitions:
        row += 1  # blank separator before next block
        row = _write_label(ws, row, "■画面遷移")
        for t in layout.screen_transitions[:6]:
            row = _write_bullet(ws, row, f"・{t}", indent=True)
    return row


# ─── S1+ per-section blocks (rows 28+) ───────────────────────────────────────

def _group_items_by_section(items: list[ItemEntry]) -> dict[str, list[ItemEntry]]:
    """Group items preserving section order. Items without section go to '(その他)'."""
    groups: dict[str, list[ItemEntry]] = {}
    for item in items:
        key = item.section or "(その他)"
        groups.setdefault(key, []).append(item)
    return groups


def _write_section_block(
    ws: Worksheet,
    section_index: int,
    section_name: str,
    items: list[ItemEntry],
    start_row: int,
) -> tuple[int, int]:
    """Write one S{n} section block (title + subtitle + mapping table).

    Returns (anchor_row_for_image, end_row_after_table).
    """
    # Title row: ■ S{n}: {section_name} (N項目) — merged A:AX
    count = len(items)
    title_text = f"■ S{section_index}: {section_name}（{count}項目）"
    _safe_merge(ws, start_row, TITLE_COL_START, TITLE_COL_END)
    cell = ws.cell(row=start_row, column=TITLE_COL_START, value=title_text)
    cell.font = TITLE_FONT
    cell.fill = TITLE_FILL
    ws.row_dimensions[start_row].height = 18

    # Subtitle row on right side
    subtitle_row = start_row + 1
    _safe_merge(ws, subtitle_row, MAP_NAME_COL_START, MAP_TYPE_COL_END)
    sub_cell = ws.cell(row=subtitle_row, column=MAP_NAME_COL_START,
                       value=f"■ {section_name}")
    sub_cell.font = LABEL_FONT

    # Header row: 項目名 | 種別
    header_row = subtitle_row + 1
    _safe_merge(ws, header_row, MAP_NAME_COL_START, MAP_NAME_COL_END)
    _safe_merge(ws, header_row, MAP_TYPE_COL_START, MAP_TYPE_COL_END)
    name_cell = ws.cell(row=header_row, column=MAP_NAME_COL_START, value="項目名")
    name_cell.font = MAP_HEADER_FONT
    name_cell.fill = MAP_HEADER_FILL
    name_cell.alignment = Alignment(horizontal="center", vertical="center")
    type_cell = ws.cell(row=header_row, column=MAP_TYPE_COL_START, value="種別")
    type_cell.font = MAP_HEADER_FONT
    type_cell.fill = MAP_HEADER_FILL
    type_cell.alignment = Alignment(horizontal="center", vertical="center")

    # Item rows
    for i, item in enumerate(items):
        item_row = header_row + 1 + i
        _safe_merge(ws, item_row, MAP_NAME_COL_START, MAP_NAME_COL_END)
        _safe_merge(ws, item_row, MAP_TYPE_COL_START, MAP_TYPE_COL_END)
        n_cell = ws.cell(row=item_row, column=MAP_NAME_COL_START,
                         value=f"{i + 1}. {item.item_name}")
        n_cell.font = MAP_CELL_FONT
        n_cell.alignment = MAP_CELL_ALIGN
        t_cell = ws.cell(row=item_row, column=MAP_TYPE_COL_START,
                         value=str(item.component_type))
        t_cell.font = MAP_CELL_FONT
        t_cell.alignment = MAP_CELL_ALIGN

    end_row = header_row + 1 + count - 1  # last item row
    # Image anchor row = subtitle row (image is on left of subtitle)
    return subtitle_row, end_row


def _write_s1_plus_sections(
    ws: Worksheet, item_list: ItemList, s0_end_row: int,
) -> list[dict]:
    """Write all S1+ sections below S0 (starting after s0_end_row + spacer).

    Returns section_anchors list.
    Each entry: {index, name, anchor_row, end_row, count, title_row}
    """
    groups = _group_items_by_section(item_list.entries)
    if not groups:
        return []

    section_anchors: list[dict] = []
    # Start S1 below S0 content + 2-row spacer, minimum row 28
    current_row = max(S1_START_ROW, s0_end_row + 2)

    for idx, (section_name, items) in enumerate(groups.items(), start=1):
        anchor_row, end_row = _write_section_block(
            ws, idx, section_name, items, current_row,
        )
        section_anchors.append({
            "index": idx,
            "name": section_name,
            "anchor_row": anchor_row,
            "end_row": end_row,
            "count": len(items),
            "title_row": current_row,
        })
        # Next section starts after current end_row + spacer
        current_row = end_row + SECTION_SPACER + 1

    return section_anchors


def write_layout(ctx: WorkbookContext, layout: Layout,
                 item_list: ItemList | None = None) -> list[dict]:
    """Populate 画面レイアウト sheet with S0 + S1+ sections.

    Returns section_anchors for image_embedder to use.
    """
    ws = ctx.wb["画面レイアウト"]
    _clear_all_content(ws)
    _set_column_widths(ws)
    _write_s0_title(ws)
    screen_name_jp = ctx.wb["画面項目一覧"]["Q2"].value or "(画面)"
    s0_end_row = _write_s0_blocks(ws, layout, str(screen_name_jp))

    # S1+ sections from item_list (if provided)
    if item_list is not None and item_list.entries:
        return _write_s1_plus_sections(ws, item_list, s0_end_row)
    return []
