"""Integration test — validate synthetic Document through all validator gates."""
from __future__ import annotations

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
    FunctionSpec,
    ImplNotes,
    ItemList,
    ItemEntry,
    Layout,
    Revision,
    Sql,
    SqlEntry,
    Transfer,
    Validation,
    ValidationEntry,
)
from validator import validate


def _base_header() -> CommonHeader:
    return CommonHeader(
        system_name="TGC", phase="ED", screen_name_jp="テスト",
        screen_name_physical="Test", author="a", created_date="2026/04/09",
        version="1.00", screen_id="TEST0001",
    )


def _mk_doc(**overrides) -> Document:
    """Build a valid Document with optional field overrides."""
    defaults = dict(
        header=_base_header(),
        cover=Cover(project_name="P", phase="ED", screen_name_jp="テスト",
                    document_no="DOC", version="1.00"),
        revision=Revision(),
        layout=Layout(),
        item_list=ItemList(entries=[
            ItemEntry(section="検索条件", no=1, item_name="氏名",
                      component_type="TextInput", data_type="String",
                      db_col="name"),
        ]),
        control=Control(entries=[
            ControlItem(section="検索条件", no=1, item_name="氏名",
                        edit_mode="〇", remarks="reason"),
        ]),
        transfer=Transfer(),
        events=Events(),
        validation=Validation(),
        function_spec=FunctionSpec(),
        behaviors=Behaviors(),
        sql=Sql(),
        impl_notes=ImplNotes(),
    )
    defaults.update(overrides)
    return Document(**defaults)


@pytest.mark.unit
class TestValidConfiguration:
    def test_valid_document_passes(self):
        doc = _mk_doc()
        report = validate(doc)
        assert report.passed is True, f"unexpected issues: {report.issues}"


@pytest.mark.unit
class TestCsi001:
    def test_control_item_not_in_item_list(self):
        doc = _mk_doc(control=Control(entries=[
            ControlItem(section="検索条件", no=99, item_name="存在しない",
                        edit_mode="〇", remarks="r"),
        ]))
        report = validate(doc)
        csi_001 = [i for i in report.issues if i.id == "CSI-001"]
        assert len(csi_001) == 1
        assert csi_001[0].severity == "ERROR"
        assert report.passed is False


@pytest.mark.unit
class TestBusinessRules:
    def test_duplicate_db_col_same_item_name_flagged(self):
        """V-ITEM-010 WARNING: only fires when BOTH db_col AND item_name match.

        Downgraded from ERROR → WARNING in v3.0: TDC patterns legitimately
        reuse bind fields like `cdNm` across different DropDownList items.
        True duplicate = same (section, db_col, item_name).
        """
        doc = _mk_doc(item_list=ItemList(entries=[
            ItemEntry(section="S1", no=1, item_name="A",
                      component_type="TextInput", data_type="String", db_col="sameProp"),
            ItemEntry(section="S1", no=2, item_name="A",  # same name = dup
                      component_type="TextInput", data_type="String", db_col="sameProp"),
        ]))
        report = validate(doc)
        dups = [i for i in report.issues if i.id == "V-ITEM-010"]
        assert len(dups) == 1
        assert dups[0].severity == "WARNING"

    def test_duplicate_db_col_different_item_name_ok(self):
        """Two items with same db_col but different item_name → NO warning."""
        doc = _mk_doc(item_list=ItemList(entries=[
            ItemEntry(section="S1", no=1, item_name="A",
                      component_type="TextInput", data_type="String", db_col="cdNm"),
            ItemEntry(section="S1", no=2, item_name="B",
                      component_type="TextInput", data_type="String", db_col="cdNm"),
        ]))
        report = validate(doc)
        dups = [i for i in report.issues if i.id == "V-ITEM-010"]
        assert len(dups) == 0, "should NOT flag — different item_name"

    def test_non_camelcase_db_col_warning(self):
        doc = _mk_doc(item_list=ItemList(entries=[
            ItemEntry(section="S1", no=1, item_name="A",
                      component_type="TextInput", data_type="String", db_col="snake_case"),
        ]))
        # Also need matching control entry to pass CSI-001
        doc = _mk_doc(
            item_list=ItemList(entries=[
                ItemEntry(section="S1", no=1, item_name="A",
                          component_type="TextInput", data_type="String", db_col="snake_case"),
            ]),
            control=Control(entries=[
                ControlItem(section="S1", no=1, item_name="A",
                            edit_mode="〇", remarks="r"),
            ]),
        )
        report = validate(doc)
        warns = [i for i in report.issues if i.id == "V-ITEM-009"]
        assert len(warns) == 1
        assert warns[0].severity == "WARNING"


@pytest.mark.unit
class TestSqlUnique:
    def test_duplicate_sql_id(self):
        doc = _mk_doc(sql=Sql(entries=[
            SqlEntry(sql_id="SQL-001", sql_type="SELECT", used_by="x", sql_text="SELECT 1"),
            SqlEntry(sql_id="SQL-001", sql_type="SELECT", used_by="y", sql_text="SELECT 2"),
        ]))
        report = validate(doc)
        dups = [i for i in report.issues if i.id == "V-SQL-001" and i.severity == "ERROR"]
        assert len(dups) == 1


@pytest.mark.unit
class TestValidationMessageId:
    def test_error_severity_needs_msg_id(self):
        doc = _mk_doc(validation=Validation(entries=[
            ValidationEntry(no=1, kind="必須チェック", check_summary="x",
                            check_detail="y", message_severity="Error", message_id=None),
        ]))
        report = validate(doc)
        errs = [i for i in report.issues if i.id == "V-VAL-002"]
        assert len(errs) == 1
        assert errs[0].severity == "ERROR"


@pytest.mark.unit
class TestJpLinter:
    def test_zenkaku_in_screen_id(self):
        header = _base_header()
        header.screen_id = "ＴＥＳＴ００１"
        doc = _mk_doc(header=header)
        report = validate(doc)
        jp = [i for i in report.issues if i.id == "JP-LINT-01"]
        assert any("screen_id" in i.field_path for i in jp)


@pytest.mark.unit
def test_validator_does_not_mutate_document():
    """Validator must be a pure function — Document unchanged after validation."""
    doc = _mk_doc()
    original_dump = doc.model_dump()
    validate(doc)
    assert doc.model_dump() == original_dump
