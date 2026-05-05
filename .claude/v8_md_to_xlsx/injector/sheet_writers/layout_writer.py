"""画面レイアウト (Screen Layout) writer — dynamic section block injection.

Template structure (画面レイアウト sheet):
  S0 block (rows 4-27): overview, functions, rules, composition, transitions
  Section prototype block (rows 28-33): 1 block cloned N times for N sections
    Row +0: [A]  ■ {{...}}   ← section title (merged A:AX)
    Row +1: [AF] ■ {{...}}   ← area type label
    Row +2: [AF] 項目名 [AP] 種別  ← header (static)
    Row +3: [AF] {{}} [AP] {{}}   ← item slot 1
    Row +4: [AF] {{}} [AP] {{}}   ← item slot 2
    Row +5: [AF] {{}} [AP] {{}}   ← item slot 3 (template default)
"""
from __future__ import annotations

from openpyxl.utils.cell import column_index_from_string
from openpyxl.worksheet.worksheet import Worksheet

from models.sheets import ItemList, Layout
from ..merge_safe_writer import insert_rows_safe
from ..template_loader import WorkbookContext

_COL = column_index_from_string
AF = _COL("AF")
AG = _COL("AG")
AP = _COL("AP")

# S0 named placeholder rows
_S0_ROWS = {
    "function":    [9, 10, 11, 12, 13, 14],
    "rule":        [16, 17, 18, 19, 20],
    "composition": [22, 23, 24],
    "transition":  [26, 27],
}

# Section prototype block in template: starts at row 28, 6 rows total
_PROTO_START = 28   # first row of prototype block
_PROTO_ROWS  = 6    # rows per block: title + area_type + header + 3 slots
_PROTO_SLOTS = 3    # item slots in prototype


def _set_cell(ws: Worksheet, row: int, col: int, value: object) -> None:
    cell = ws.cell(row=row, column=col)
    if cell.__class__.__name__ != "MergedCell":
        cell.value = value


def _clone_row(ws: Worksheet, src_row: int, dst_row: int) -> None:
    from ..cell_style_cloner import clone_row_styles
    clone_row_styles(ws, src_row, dst_row, max_col=60)


def _fill_slots(ws: Worksheet, rows: list[int], items: list[str], col: int) -> None:
    for i, row in enumerate(rows):
        _set_cell(ws, row, col, items[i] if i < len(items) else None)


def _write_s0(ws: Worksheet, layout: Layout, screen_name_jp: str) -> None:
    _set_cell(ws, 4, _COL("A"), "■ S0: 画面全体レイアウト")

    overview_parts = []
    if layout.screen_type and screen_name_jp:
        overview_parts.append(f"本画面は「{layout.screen_type}」カテゴリの{screen_name_jp}画面です。")
    if layout.purpose:
        overview_parts.append(layout.purpose)
    _set_cell(ws, 6, AF, "\n".join(overview_parts) if overview_parts else None)

    functions = [f"・{f}" for f in layout.functions] if layout.functions else []
    _fill_slots(ws, _S0_ROWS["function"], functions, AG)

    rules = [f"・{r}" for r in layout.business_rules] if layout.business_rules else []
    _fill_slots(ws, _S0_ROWS["rule"], rules, AG)

    comps = [f"・{c}" for c in layout.screen_composition] if layout.screen_composition else []
    _fill_slots(ws, _S0_ROWS["composition"], comps, AG)

    trans = layout.screen_transitions or []
    _set_cell(ws, _S0_ROWS["transition"][0], AG, f"・{trans[0]}" if len(trans) > 0 else None)
    _set_cell(ws, _S0_ROWS["transition"][1], AG, f"・{trans[1]}" if len(trans) > 1 else None)


def _group_items_from_item_list(item_list: ItemList) -> dict[str, list[tuple[str, str]]]:
    groups: dict[str, list[tuple[str, str]]] = {}
    for entry in item_list.entries:
        key = entry.section or "(その他)"
        groups.setdefault(key, []).append((entry.item_name, str(entry.component_type)))
    return groups


def _write_section_block(
    ws: Worksheet,
    block_start: int,
    section_idx: int,
    section_name: str,
    items: list[tuple[str, str]],
) -> int:
    """Write one section block starting at block_start.
    Inserts extra item rows if len(items) > _PROTO_SLOTS.
    Returns number of extra rows inserted.
    """
    title_row     = block_start
    area_type_row = block_start + 1
    # row +2 is header (static, no write needed)
    item_start    = block_start + 3
    n = len(items)

    _set_cell(ws, title_row,     _COL("A"), f"■ S{section_idx}: {section_name}（{n}項目）")
    _set_cell(ws, area_type_row, AF,        f"■ {section_name}")

    extra = max(0, n - _PROTO_SLOTS)
    if extra > 0:
        insert_rows_safe(ws, item_start + _PROTO_SLOTS, extra)
        for i in range(extra):
            _clone_row(ws, item_start, item_start + _PROTO_SLOTS + i)

    for i, (name, itype) in enumerate(items):
        _set_cell(ws, item_start + i, AF, f"{i + 1}. {name}")
        _set_cell(ws, item_start + i, AP, itype)

    # Clear unused prototype slots
    for i in range(n, _PROTO_SLOTS):
        _set_cell(ws, item_start + i, AF, None)
        _set_cell(ws, item_start + i, AP, None)

    return extra


def write_layout(
    ctx: WorkbookContext,
    layout: Layout,
    item_list: ItemList | None = None,
) -> list[dict]:
    """Populate 画面レイアウト sheet.

    Clones the section prototype block (rows 28-33) once per section group
    found in 1.4 表示項目, then deletes the unused prototype rows.
    """
    ws = ctx.wb["画面レイアウト"]
    screen_name_jp = str(ctx.wb["画面項目一覧"]["Q2"].value or "")

    _write_s0(ws, layout, screen_name_jp)

    section_anchors: list[dict] = []

    if item_list is None or not item_list.entries:
        # No sections — delete the prototype block entirely
        ws.delete_rows(idx=_PROTO_START, amount=_PROTO_ROWS)
        return section_anchors

    groups = _group_items_from_item_list(item_list)
    n_sections = len(groups)

    # Clone prototype block for sections 2..N (section 1 reuses the prototype rows)
    if n_sections > 1:
        insert_rows_safe(ws, _PROTO_START + _PROTO_ROWS, (n_sections - 1) * _PROTO_ROWS)
        for i in range(1, n_sections):
            for r in range(_PROTO_ROWS):
                _clone_row(ws, _PROTO_START + r, _PROTO_START + i * _PROTO_ROWS + r)

    # Write each section block
    row_offset = 0
    for idx, (section_name, items) in enumerate(groups.items(), start=1):
        block_start = _PROTO_START + (idx - 1) * _PROTO_ROWS + row_offset
        extra = _write_section_block(ws, block_start, idx, section_name, items)
        row_offset += extra
        section_anchors.append({
            "index": idx,
            "name": section_name,
            "title_row": block_start,
            "anchor_row": block_start,
            "end_row": block_start + 3 + len(items) - 1,
            "count": len(items),
        })

    return section_anchors
