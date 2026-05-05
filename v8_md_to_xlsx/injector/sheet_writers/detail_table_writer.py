"""Append Japanese detail tables to business sheets."""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from openpyxl.styles import Alignment, Font, PatternFill, Side, Border
from openpyxl.worksheet.worksheet import Worksheet

from models import Document
from models.sheets import (
    ControlItem,
    EventEntry,
    ItemEntry,
    LayoutSection,
    TransferEntry,
    ValidationEntry,
)

from ..template_loader import WorkbookContext


@dataclass(frozen=True)
class DetailRow:
    item: str
    value: Any
    category: str


_TITLE_FILL = PatternFill("solid", fgColor="D9EAF7")
_HEADER_FILL = PatternFill("solid", fgColor="EAF2F8")
_THIN_BORDER = Border(
    left=Side(style="thin", color="B7B7B7"),
    right=Side(style="thin", color="B7B7B7"),
    top=Side(style="thin", color="B7B7B7"),
    bottom=Side(style="thin", color="B7B7B7"),
)


def _stringify(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "有" if value else "無"
    return str(value)


def _append_detail_table(ws: Worksheet, rows: Iterable[DetailRow]) -> int:
    rows = list(rows)
    start_row = ws.max_row + 2

    title = ws.cell(start_row, 1)
    title.value = "詳細"
    title.font = Font(bold=True)
    title.fill = _TITLE_FILL
    title.alignment = Alignment(horizontal="left", vertical="center")

    header_row = start_row + 1
    header_cells = [
        (1, 2, "番号"),
        (3, 4, "対象項目"),
        (5, 11, "詳細内容"),
        (12, 14, "関連区分"),
    ]
    for start_col, end_col, label in header_cells:
        if end_col > start_col:
            ws.merge_cells(
                start_row=header_row,
                start_column=start_col,
                end_row=header_row,
                end_column=end_col,
            )
        cell = ws.cell(header_row, start_col)
        cell.value = label
        cell.font = Font(bold=True)
        cell.fill = _HEADER_FILL
        cell.border = _THIN_BORDER
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        for col in range(start_col + 1, end_col + 1):
            ws.cell(header_row, col).border = _THIN_BORDER

    if not rows:
        rows = [DetailRow(item="対象データ", value="なし", category="対象データなし")]

    for idx, row in enumerate(rows, start=1):
        excel_row = header_row + idx
        ws.merge_cells(start_row=excel_row, start_column=1, end_row=excel_row, end_column=2)
        ws.merge_cells(start_row=excel_row, start_column=3, end_row=excel_row, end_column=4)
        ws.merge_cells(start_row=excel_row, start_column=5, end_row=excel_row, end_column=11)
        ws.merge_cells(start_row=excel_row, start_column=12, end_row=excel_row, end_column=14)
        values = {
            1: idx,
            3: row.item,
            5: _stringify(row.value),
            12: row.category,
        }
        for col, value in values.items():
            cell = ws.cell(excel_row, col)
            cell.value = value
            cell.border = _THIN_BORDER
            cell.alignment = Alignment(vertical="top", wrap_text=True)
        for col in [2, 4] + list(range(6, 12)) + [13, 14]:
            ws.cell(excel_row, col).border = _THIN_BORDER

    return 2 + len(rows)


def _item_detail_rows(entries: list[ItemEntry]) -> list[DetailRow]:
    rows: list[DetailRow] = []
    for entry in entries:
        category = entry.section or "未分類"
        summary = f"入力方式は{entry.component_type}、データ型は{entry.data_type}です"
        if entry.db_col:
            summary += f"。物理項目は{entry.db_col}です"
        required = _required_sentence(entry)
        if required:
            summary += f"。{required}"
        if entry.remarks:
            summary += f"。補足: {entry.remarks}"
        rows.append(DetailRow(entry.item_name, summary, category))
    return rows


def _required_sentence(entry: ItemEntry) -> str:
    required_modes = []
    if entry.required_search:
        required_modes.append(f"検索時={entry.required_search}")
    if entry.required_insert:
        required_modes.append(f"登録時={entry.required_insert}")
    if entry.required_update:
        required_modes.append(f"更新時={entry.required_update}")
    if entry.required_delete:
        required_modes.append(f"削除時={entry.required_delete}")
    return "必須条件は" + "、".join(required_modes) + "です" if required_modes else ""


def _layout_detail_rows(entries: list[LayoutSection]) -> list[DetailRow]:
    rows: list[DetailRow] = []
    for section in entries:
        category = "レイアウト領域"
        summary = f"{section.id}のレイアウト領域です。関連項目数は{len(section.mapping_table)}件です"
        if section.overview_text:
            summary += f"。概要: {section.overview_text}"
        if section.screenshot_path:
            summary += f"。参照画像: {section.screenshot_path}"
        rows.append(DetailRow(section.name, summary, category))
    return rows


def _layout_detail_rows_from_items(entries: list[ItemEntry]) -> list[DetailRow]:
    rows: list[DetailRow] = []
    counts: dict[str, int] = {}
    for entry in entries:
        section = entry.section or "未分類"
        counts[section] = counts.get(section, 0) + 1
    for index, (section, count) in enumerate(counts.items(), start=1):
        rows.append(DetailRow(section, f"S{index}のレイアウト領域です。関連項目数は{count}件です", "レイアウト領域"))
    return rows


def _control_detail_rows(entries: list[ControlItem]) -> list[DetailRow]:
    rows: list[DetailRow] = []
    for entry in entries:
        category = entry.section or "制御区分"
        summary = (
            f"編集状態は{entry.edit_mode or '未設定'}、"
            f"表示条件は{entry.search_mode or '未設定'}、"
            f"追加条件は{entry.add_mode or '未設定'}です"
        )
        if entry.remarks:
            summary += f"。補足: {entry.remarks}"
        rows.append(DetailRow(entry.item_name, summary, category))
    return rows


def _transfer_detail_rows(entries: list[TransferEntry]) -> list[DetailRow]:
    rows: list[DetailRow] = []
    for entry in entries:
        category = "データ移送"
        summary = f"DTO物理名は{entry.dto_phys_name}、データ型は{entry.data_type}です"
        if entry.db_table or entry.db_col:
            summary += f"。DB項目は{entry.db_table or ''}.{entry.db_col or ''}です"
        if entry.screen_item:
            summary += f"。画面項目「{entry.screen_item}」と対応します"
        if entry.remarks:
            summary += f"。補足: {entry.remarks}"
        rows.append(DetailRow(entry.dto_info, summary, category))
    return rows


def _event_detail_rows(entries: list[EventEntry]) -> list[DetailRow]:
    rows: list[DetailRow] = []
    for entry in entries:
        category = str(entry.event_kind)
        summary = f"{entry.event_kind}イベントです。処理内容は「{entry.event_detail}」です"
        summary += (
            f"。画面遷移は{entry.navigation or '未設定'}、"
            f"部分更新は{entry.partial_update or '未設定'}、"
            f"再読み込みは{entry.reload or '未設定'}です"
        )
        if entry.remarks:
            summary += f"。補足: {entry.remarks}"
        rows.append(DetailRow(entry.event_name, summary, category))
    return rows


def _validation_detail_rows(entries: list[ValidationEntry]) -> list[DetailRow]:
    rows: list[DetailRow] = []
    for entry in entries:
        category = str(entry.kind)
        summary = f"{entry.kind}のチェックです。チェック内容は「{entry.check_detail}」です"
        summary += f"。メッセージ重要度は{entry.message_severity}です"
        if entry.message_id:
            summary += f"。メッセージIDは{entry.message_id}です"
        if entry.remarks:
            summary += f"。補足: {entry.remarks}"
        rows.append(DetailRow(entry.check_summary, summary, category))
    return rows


def append_business_detail_tables(ctx: WorkbookContext, document: Document) -> dict[str, int]:
    """Append detail blocks to business sheets, excluding cover and revision."""
    layout_rows = _layout_detail_rows(document.layout.sections)
    if not layout_rows:
        layout_rows = _layout_detail_rows_from_items(document.item_list.entries)

    specs = [
        ("画面レイアウト", layout_rows),
        ("画面項目一覧", _item_detail_rows(document.item_list.entries)),
        ("項目制御仕様", _control_detail_rows(document.control.entries)),
        ("項目移送一覧", _transfer_detail_rows(document.transfer.entries)),
        ("イベント一覧", _event_detail_rows(document.events.entries)),
        ("バリデーション仕様", _validation_detail_rows(document.validation.entries)),
    ]

    added_rows: dict[str, int] = {}
    for sheet_name, rows in specs:
        added_rows[sheet_name] = _append_detail_table(ctx.wb[sheet_name], rows)
    return added_rows
