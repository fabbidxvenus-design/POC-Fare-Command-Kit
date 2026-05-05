"""Create 4 extended sheets (機能仕様, 振る舞い定義, SQL定義, 実装ノート).

Approach: start from a cloned copy of 画面項目一覧 to inherit common header rows 1-2
styles, then strip its body (data rows + section labels), and write schema-driven
column headers + 3 placeholder rows on top.

The 画面項目一覧 template has 66 columns; new sheets use narrower ranges (A:AW ≈ 49
cols) so trailing columns are left as-is (empty).
"""
from __future__ import annotations

from copy import copy as style_copy
from dataclasses import dataclass

from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.workbook.workbook import Workbook
from openpyxl.worksheet.worksheet import Worksheet

# Schema-driven column layout per extended sheet.
# Each entry: (col_letter, label, span) where span is # columns to merge including start.
ExtHeaderRow = list[tuple[str, str, int]]


@dataclass
class ExtendedSheetSpec:
    name: str
    title: str
    headers: ExtHeaderRow  # row 5 column headers
    row4_title: str  # label at A4 (e.g., "機能仕様一覧")
    placeholder_cols: dict[str, str]  # col letter → semantic name for placeholders


EXTENDED_SHEETS: list[ExtendedSheetSpec] = [
    ExtendedSheetSpec(
        name="機能仕様",
        title="機能仕様",
        row4_title="機能一覧",
        headers=[
            ("A", "NO", 3), ("D", "機能名", 5), ("I", "概要", 12),
            ("U", "詳細", 26), ("AU", "備考", 3),
        ],
        placeholder_cols={"A": "no", "D": "func_name", "I": "summary",
                          "U": "detail", "AU": "remarks"},
    ),
    ExtendedSheetSpec(
        name="振る舞い定義",
        title="振る舞い定義",
        row4_title="処理一覧",
        headers=[
            ("A", "NO", 3), ("D", "処理名", 5), ("I", "Scenario", 10),
            ("S", "処理フロー", 13), ("AF", "サーバーサイド処理", 12), ("AR", "備考", 6),
        ],
        placeholder_cols={"A": "no", "D": "proc_name", "I": "scenario",
                          "S": "flow", "AF": "server_proc", "AR": "remarks"},
    ),
    ExtendedSheetSpec(
        name="SQL定義",
        title="SQL定義",
        row4_title="SQL一覧",
        headers=[
            ("A", "SQL-ID", 3), ("D", "Type", 4), ("H", "Used By", 11), ("S", "SQL文", 31),
        ],
        placeholder_cols={"A": "sql_id", "D": "type", "H": "used_by", "S": "sql_text"},
    ),
    ExtendedSheetSpec(
        name="実装ノート",
        title="実装ノート",
        row4_title="実装注意事項",
        headers=[
            ("A", "NO", 3), ("D", "区分", 4), ("H", "項目", 11),
            ("S", "内容", 25), ("AR", "Owner", 4), ("AV", "Status", 2),
        ],
        placeholder_cols={"A": "no", "D": "category", "H": "topic",
                          "S": "content", "AR": "owner", "AV": "status"},
    ),
]

COL_HEADER_FILL = PatternFill(start_color="FFBDD7EE", end_color="FFBDD7EE", fill_type="solid")
COL_HEADER_FONT = Font(name="ＭＳ Ｐゴシック", size=11, bold=True)
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _copy_common_header(src: Worksheet, dst: Worksheet, max_col: int = 45) -> None:
    """Copy rows 1-2 values + styles from src to dst (common header region)."""
    for row_idx in (1, 2):
        for col_idx in range(1, max_col + 1):
            src_cell = src.cell(row_idx, col_idx)
            dst_cell = dst.cell(row_idx, col_idx)
            if src_cell.value is not None:
                dst_cell.value = src_cell.value
            if src_cell.has_style:
                dst_cell.font = style_copy(src_cell.font)
                dst_cell.fill = style_copy(src_cell.fill)
                dst_cell.alignment = style_copy(src_cell.alignment)
                dst_cell.border = style_copy(src_cell.border)
                dst_cell.number_format = src_cell.number_format

    # Replicate row heights
    if 1 in src.row_dimensions:
        dst.row_dimensions[1].height = src.row_dimensions[1].height
    if 2 in src.row_dimensions:
        dst.row_dimensions[2].height = src.row_dimensions[2].height


def _col_letter_add(letter: str, offset: int) -> str:
    """Return column letter offset positions to the right of `letter`."""
    from openpyxl.utils.cell import column_index_from_string, get_column_letter
    return get_column_letter(column_index_from_string(letter) + offset)


def _write_headers(ws: Worksheet, spec: ExtendedSheetSpec) -> None:
    """Write sheet title (A1 inherited or here), row 4 title, row 5 column headers."""
    # Sheet title cell A1 already copied from reference, but value is source sheet's
    # title. Overwrite:
    ws["A1"] = spec.title

    # Row 4: small section label
    cell_r4 = ws["A4"]
    cell_r4.value = spec.row4_title
    cell_r4.font = Font(name="ＭＳ Ｐゴシック", size=11, bold=True)

    # Row 5: column headers with merges
    for start_letter, label, span in spec.headers:
        end_letter = _col_letter_add(start_letter, span - 1)
        start_coord = f"{start_letter}5"
        end_coord = f"{end_letter}5"
        ws[start_coord] = label
        ws[start_coord].font = COL_HEADER_FONT
        ws[start_coord].fill = COL_HEADER_FILL
        ws[start_coord].alignment = CENTER
        if span > 1:
            ws.merge_cells(f"{start_coord}:{end_coord}")


def _write_placeholder_rows(ws: Worksheet, spec: ExtendedSheetSpec, n_rows: int = 3) -> None:
    """Write 3 placeholder seed rows starting at row 6."""
    for seed_idx in range(n_rows):
        row_idx = 6 + seed_idx
        for col_letter, semantic in spec.placeholder_cols.items():
            ws[f"{col_letter}{row_idx}"] = f"{{{{{semantic}_{seed_idx + 1}}}}}"


def build_extended_sheets(wb: Workbook, reference_sheet_name: str = "画面項目一覧") -> list[str]:
    """Create all 4 extended sheets and return list of created names.

    Skips sheets that already exist (idempotent).
    """
    if reference_sheet_name not in wb.sheetnames:
        raise ValueError(f"Reference sheet '{reference_sheet_name}' not found")
    ref_ws = wb[reference_sheet_name]

    created: list[str] = []
    for spec in EXTENDED_SHEETS:
        if spec.name in wb.sheetnames:
            continue
        ws = wb.create_sheet(title=spec.name)
        _copy_common_header(ref_ws, ws)
        _write_headers(ws, spec)
        _write_placeholder_rows(ws, spec)
        created.append(spec.name)
    return created
