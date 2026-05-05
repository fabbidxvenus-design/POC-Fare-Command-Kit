"""Detail table injection tests."""
from __future__ import annotations

from openpyxl import load_workbook

from injector import inject
from parser.md_parser import parse_md


def _find_value(ws, value: str) -> tuple[int, int] | None:
    for row in ws.iter_rows():
        for cell in row:
            if cell.value == value:
                return cell.row, cell.column
    return None


def test_inject_appends_japanese_detail_tables_to_business_sheets(
    template_path,
    sample_loader,
    tmp_path,
) -> None:
    sample = sample_loader("DriverMaster")
    document, _warnings = parse_md(sample.md_path)
    out = tmp_path / "driver.xlsx"

    inject(document, template_path, out)

    wb = load_workbook(out)
    detail_sheets = [
        "画面レイアウト",
        "画面項目一覧",
        "項目制御仕様",
        "項目移送一覧",
        "イベント一覧",
        "バリデーション仕様",
    ]
    for sheet_name in detail_sheets:
        ws = wb[sheet_name]
        detail_cell = _find_value(ws, "詳細")
        assert detail_cell is not None, f"{sheet_name} should have a 詳細 block"
        header_row = detail_cell[0] + 1
        headers = [
            ws.cell(header_row, 1).value,
            ws.cell(header_row, 3).value,
            ws.cell(header_row, 5).value,
            ws.cell(header_row, 12).value,
        ]
        assert headers == ["番号", "対象項目", "詳細内容", "関連区分"]

    assert _find_value(wb["表紙"], "詳細") is None
    assert _find_value(wb["改訂履歴"], "詳細") is None


def test_detail_tables_include_values_from_markdown(
    template_path,
    sample_loader,
    tmp_path,
) -> None:
    sample = sample_loader("DriverMaster")
    document, _warnings = parse_md(sample.md_path)
    out = tmp_path / "driver.xlsx"

    inject(document, template_path, out)

    wb = load_workbook(out)
    assert _find_value(wb["画面項目一覧"], "ドライバーCD") is not None
    assert _find_value(wb["画面レイアウト"], "検索条件エリア") is not None


def test_detail_content_is_readable_japanese_not_raw_key_value_dump(
    template_path,
    sample_loader,
    tmp_path,
) -> None:
    sample = sample_loader("DriverMaster")
    document, _warnings = parse_md(sample.md_path)
    out = tmp_path / "driver.xlsx"

    inject(document, template_path, out)

    wb = load_workbook(out)
    ws = wb["画面項目一覧"]
    detail_row, _ = _find_value(ws, "詳細")
    first_detail = ws.cell(detail_row + 2, 5).value
    assert "入力方式は" in first_detail
    assert "物理名:" not in first_detail
    assert "種別:" not in first_detail


def test_detail_related_category_is_excel_reader_friendly_japanese(
    template_path,
    sample_loader,
    tmp_path,
) -> None:
    sample = sample_loader("DriverMaster")
    document, _warnings = parse_md(sample.md_path)
    out = tmp_path / "driver.xlsx"

    inject(document, template_path, out)

    wb = load_workbook(out)
    ws = wb["画面項目一覧"]
    detail_row, _ = _find_value(ws, "詳細")
    related_category = ws.cell(detail_row + 2, 12).value
    assert related_category == "検索条件エリア"
    for row in range(detail_row + 2, ws.max_row + 1):
        value = ws.cell(row, 12).value or ""
        assert "Markdown" not in value
        assert "1." not in value


def test_detail_tables_do_not_change_existing_column_widths(
    template_path,
    sample_loader,
    tmp_path,
) -> None:
    sample = sample_loader("DriverMaster")
    document, _warnings = parse_md(sample.md_path)
    before = load_workbook(template_path)
    out = tmp_path / "driver.xlsx"

    inject(document, template_path, out)

    after = load_workbook(out)
    for sheet_name in [
        "画面レイアウト",
        "画面項目一覧",
        "項目制御仕様",
        "項目移送一覧",
        "イベント一覧",
        "バリデーション仕様",
    ]:
        for col in ["A", "B", "C", "D"]:
            assert (
                after[sheet_name].column_dimensions[col].width
                == before[sheet_name].column_dimensions[col].width
            )


def test_item_detail_uses_one_row_per_markdown_item(
    template_path,
    sample_loader,
    tmp_path,
) -> None:
    sample = sample_loader("DriverMaster")
    document, _warnings = parse_md(sample.md_path)
    out = tmp_path / "driver.xlsx"

    inject(document, template_path, out)

    wb = load_workbook(out)
    ws = wb["画面項目一覧"]
    detail_row, _ = _find_value(ws, "詳細")
    header_row = detail_row + 1
    data_rows = ws.max_row - header_row
    assert data_rows == len(document.item_list.entries)


def test_detail_table_merges_long_text_cells_without_column_width_changes(
    template_path,
    sample_loader,
    tmp_path,
) -> None:
    sample = sample_loader("DriverMaster")
    document, _warnings = parse_md(sample.md_path)
    before = load_workbook(template_path)
    out = tmp_path / "driver.xlsx"

    inject(document, template_path, out)

    after = load_workbook(out)
    ws = after["画面項目一覧"]
    detail_row, _ = _find_value(ws, "詳細")
    header_row = detail_row + 1
    first_data_row = header_row + 1

    merged_ranges = {str(rng) for rng in ws.merged_cells.ranges}
    assert f"A{header_row}:B{header_row}" in merged_ranges
    assert f"C{header_row}:D{header_row}" in merged_ranges
    assert f"E{header_row}:K{header_row}" in merged_ranges
    assert f"L{header_row}:N{header_row}" in merged_ranges
    assert f"A{first_data_row}:B{first_data_row}" in merged_ranges
    assert f"C{first_data_row}:D{first_data_row}" in merged_ranges
    assert f"E{first_data_row}:K{first_data_row}" in merged_ranges
    assert f"L{first_data_row}:N{first_data_row}" in merged_ranges

    for col in list("ABCDEFGHIJKLMN"):
        assert (
            ws.column_dimensions[col].width
            == before["画面項目一覧"].column_dimensions[col].width
        )
