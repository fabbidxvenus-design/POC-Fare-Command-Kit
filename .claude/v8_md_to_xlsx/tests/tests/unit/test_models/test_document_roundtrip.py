"""Document model round-trip tests.

Verify:
1. Empty/minimal Document can be constructed
2. Full Document with entries round-trips model_dump / model_validate
3. JSON round-trip preserves Japanese characters
"""
from __future__ import annotations

import json

import pytest

from models import Document
from models.common import CommonHeader
from models.sheets import (
    Behaviors,
    BehaviorEntry,
    Control,
    ControlItem,
    Cover,
    Events,
    EventEntry,
    FunctionSpec,
    FunctionEntry,
    ImplNotes,
    ImplNoteEntry,
    ItemList,
    ItemEntry,
    Layout,
    LayoutSection,
    Revision,
    RevisionEntry,
    Sql,
    SqlEntry,
    Transfer,
    TransferEntry,
    Validation,
    ValidationEntry,
)


def _minimal_doc() -> Document:
    """Build a minimal but valid Document for round-trip testing."""
    return Document(
        schema_version="2.0",
        header=CommonHeader(
            system_name="TGC",
            phase="ED:外部設計",
            screen_name_jp="テスト画面",
            screen_name_physical="TestScreen",
            author="テスト作成者",
            created_date="2026/04/09",
            version="1.00",
            screen_id="TEST0001",
        ),
        cover=Cover(
            project_name="TGC",
            phase="ED",
            screen_name_jp="テスト画面",
            document_no="DOC-001",
            version="1.00",
        ),
        revision=Revision(entries=[
            RevisionEntry(ver="1.00", target_sheet="全シート",
                          change_note="新規作成", date="2026/04/09", author="author1"),
        ]),
        layout=Layout(
            overview_summary={"画面概要": "テスト用の画面"},
            sections=[LayoutSection(id="S0", name="画面全体レイアウト")],
        ),
        item_list=ItemList(entries=[
            ItemEntry(
                section="検索条件", no=1, item_name="氏名",
                component_type="TextInput", data_type="String",
            ),
        ]),
        control=Control(entries=[
            ControlItem(section="検索条件", no=1, item_name="氏名",
                        edit_mode="〇", remarks="入力項目のため編集可"),
        ]),
        transfer=Transfer(entries=[
            TransferEntry(no=1, dto_info="検索条件DTO",
                          dto_phys_name="searchCondition", data_type="String"),
        ]),
        events=Events(entries=[
            EventEntry(no=1, event_kind="ボタン", event_name="検索",
                       event_detail="DB照会を実行"),
        ]),
        validation=Validation(entries=[
            ValidationEntry(section="検索ボタン", no=1, kind="必須チェック",
                            check_summary="必須項目確認", check_detail="氏名必須",
                            message_severity="Error", message_id="E001"),
        ]),
        function_spec=FunctionSpec(entries=[
            FunctionEntry(no=1, func_name="検索", summary="検索機能", detail="..."),
        ]),
        behaviors=Behaviors(entries=[
            BehaviorEntry(no=1, proc_name="検索処理", client_flow="1. 入力\n2. 送信"),
        ]),
        sql=Sql(entries=[
            SqlEntry(sql_id="SQL-001", sql_type="SELECT", used_by="検索処理",
                     sql_text="SELECT * FROM MTB123"),
        ]),
        impl_notes=ImplNotes(entries=[
            ImplNoteEntry(no=1, category="技術", topic="DB", content="Oracle 19c"),
        ]),
    )


@pytest.mark.unit
def test_minimal_document_constructs():
    """A minimal valid Document can be built without errors."""
    doc = _minimal_doc()
    assert doc.schema_version == "2.0"
    assert doc.cover.project_name == "TGC"
    assert len(doc.item_list.entries) == 1


@pytest.mark.unit
def test_document_model_dump_round_trip():
    """model_dump() → model_validate() produces equal Document."""
    doc = _minimal_doc()
    dumped = doc.model_dump()
    restored = Document.model_validate(dumped)
    assert restored == doc


@pytest.mark.unit
def test_document_json_round_trip_preserves_japanese():
    """JSON round-trip preserves Japanese characters (UTF-8 encode/decode)."""
    doc = _minimal_doc()
    json_str = doc.model_dump_json()
    # Japanese should survive
    data = json.loads(json_str)
    assert data["header"]["screen_name_jp"] == "テスト画面"
    assert data["item_list"]["entries"][0]["item_name"] == "氏名"
    # Re-validate
    restored = Document.model_validate_json(json_str)
    assert restored.header.screen_name_jp == "テスト画面"


@pytest.mark.unit
def test_document_strict_mode_rejects_extra_top_level():
    """Document.model_validate rejects unknown top-level keys."""
    from pydantic import ValidationError
    doc = _minimal_doc()
    dumped = doc.model_dump()
    dumped["unknown_sheet"] = {}
    with pytest.raises(ValidationError):
        Document.model_validate(dumped)


@pytest.mark.unit
def test_document_counts_match_expected():
    """Sanity: each sheet has exactly 1 entry in the minimal fixture."""
    doc = _minimal_doc()
    assert len(doc.revision.entries) == 1
    assert len(doc.item_list.entries) == 1
    assert len(doc.control.entries) == 1
    assert len(doc.transfer.entries) == 1
    assert len(doc.events.entries) == 1
    assert len(doc.validation.entries) == 1
    assert len(doc.function_spec.entries) == 1
    assert len(doc.behaviors.entries) == 1
    assert len(doc.sql.entries) == 1
    assert len(doc.impl_notes.entries) == 1
    assert len(doc.layout.sections) == 1
