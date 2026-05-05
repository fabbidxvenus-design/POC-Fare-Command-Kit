"""End-to-end injector integration test (v3.0 = 8-sheet v7.1 layout)."""
from __future__ import annotations

import pytest
from openpyxl import load_workbook

from injector import inject
from models import Document
from models.common import CommonHeader
from models.sheets import (
    Control,
    Cover,
    Events,
    EventEntry,
    ItemList,
    ItemEntry,
    Layout,
    Revision,
    RevisionEntry,
    Transfer,
    Validation,
)


def _minimal_doc() -> Document:
    return Document(
        header=CommonHeader(
            system_name="JIGS-TMS", subsystem_name="配送",
            phase="ED:外部設計", screen_name_jp="テスト画面",
            screen_name_physical="TestScreen", author="作成者",
            created_date="2026/04/09", version="1.00",
            screen_id="TEST0001", category="マスタ",
        ),
        cover=Cover(
            project_name="JIGS-TMS", phase="外部設計",
            screen_name_jp="テスト画面", document_no="DOC-001", version="1.00",
        ),
        revision=Revision(entries=[
            RevisionEntry(ver="1.00", target_sheet="全シート",
                          change_note="新規作成", date="2026/04/09", author="a"),
            RevisionEntry(ver="1.01", target_sheet="画面項目一覧",
                          change_note="項目追加", date="2026/04/10", author="b"),
        ]),
        layout=Layout(),
        item_list=ItemList(entries=[
            ItemEntry(section="検索条件", no=1, item_name="氏名",
                      component_type="TextInput", data_type="String",
                      db_col="name", length="50"),
            ItemEntry(section="検索条件", no=2, item_name="年齢",
                      component_type="NumberInput", data_type="Integer",
                      db_col="age", length="3"),
        ]),
        control=Control(),
        transfer=Transfer(),
        events=Events(entries=[
            EventEntry(no=1, event_kind="ボタン", event_name="検索",
                       event_detail="DB照会", navigation="×",
                       partial_update="〇", reload="×"),
        ]),
        validation=Validation(),
    )


@pytest.mark.unit
class TestInjectEndToEnd:
    def test_inject_writes_output_file(self, template_path, tmp_path):
        out = tmp_path / "out.xlsx"
        report = inject(_minimal_doc(), template_path, out)
        assert out.exists()
        assert len(report.sheets_written) >= 5

    def test_cover_values_written(self, template_path, tmp_path):
        """v7.1 uses X column for cover static cells (was Q in v2)."""
        out = tmp_path / "out.xlsx"
        inject(_minimal_doc(), template_path, out)
        wb = load_workbook(out, keep_vba=False)
        assert wb["表紙"]["X6"].value == "JIGS-TMS"
        assert wb["表紙"]["X12"].value == "テスト画面"

    def test_common_header_written_to_all_sheets(self, template_path, tmp_path):
        """v7.1: system_name at K1 on every sheet (was I1 in v2)."""
        out = tmp_path / "out.xlsx"
        inject(_minimal_doc(), template_path, out)
        wb = load_workbook(out, keep_vba=False)
        for sheet in ("画面項目一覧", "改訂履歴", "イベント一覧", "バリデーション仕様"):
            assert wb[sheet]["K1"].value == "JIGS-TMS", \
                f"system_name missing on {sheet}"

    def test_item_list_entries_written(self, template_path, tmp_path):
        """v7.1: item_name at H col. NR_ITEM_LIST_TABLE_START=A7 (row 6 merged section).

        Writer writes entries starting at row 7:
        - Row 7 has entry 1 (氏名)
        - Row 8 has entry 2 (年齢)
        """
        out = tmp_path / "out.xlsx"
        inject(_minimal_doc(), template_path, out)
        wb = load_workbook(out, keep_vba=False)
        ws = wb["画面項目一覧"]
        assert ws["H7"].value == "氏名"
        assert ws["H8"].value == "年齢"
        assert "{{" not in str(ws["H7"].value or "")

    def test_event_entry_written(self, template_path, tmp_path):
        """v7.1: event_name at J col (was H in v2)."""
        out = tmp_path / "out.xlsx"
        inject(_minimal_doc(), template_path, out)
        wb = load_workbook(out, keep_vba=False)
        ws = wb["イベント一覧"]
        assert ws["A6"].value == 1
        assert ws["J6"].value == "検索"

    def test_idempotent_injection(self, template_path, tmp_path):
        """inject twice → same output."""
        out1 = tmp_path / "out1.xlsx"
        out2 = tmp_path / "out2.xlsx"
        inject(_minimal_doc(), template_path, out1)
        inject(_minimal_doc(), template_path, out2)
        from tests.helpers.cell_snapshot import snapshot_workbook, diff_snapshots
        wb1 = load_workbook(out1, keep_vba=False)
        wb2 = load_workbook(out2, keep_vba=False)
        s1 = snapshot_workbook(wb1)
        s2 = snapshot_workbook(wb2)
        diffs = diff_snapshots(s1, s2)
        assert diffs == [], f"non-idempotent: {diffs[:5]}"
