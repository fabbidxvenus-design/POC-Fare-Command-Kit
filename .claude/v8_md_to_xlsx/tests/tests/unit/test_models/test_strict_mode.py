"""Verify strict mode + extra='forbid' behavior across all sheet models.

Strict mode prevents silent int→str coercion. Extra='forbid' catches typos
in field names at parse time instead of silently dropping data.
"""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from models.common import CommonHeader
from models.sheets import (
    Cover,
    EventEntry,
    FunctionEntry,
    ItemEntry,
    SqlEntry,
)


@pytest.mark.unit
class TestExtraForbid:
    def test_cover_rejects_extra_field(self):
        with pytest.raises(ValidationError) as exc:
            Cover(
                project_name="P",
                phase="ED",
                screen_name_jp="test",
                document_no="DOC-1",
                version="1.00",
                typo_field="should fail",
            )
        assert "typo_field" in str(exc.value)

    def test_item_entry_rejects_extra(self):
        with pytest.raises(ValidationError):
            ItemEntry(
                no=1,
                item_name="テスト",
                component_type="TextInput",
                data_type="String",
                unknown_field=True,
            )


@pytest.mark.unit
class TestStrictTypes:
    def test_rejects_int_for_string(self):
        with pytest.raises(ValidationError):
            Cover(
                project_name=123,  # int, not str
                phase="ED",
                screen_name_jp="test",
                document_no="DOC-1",
                version="1.00",
            )

    def test_rejects_string_for_int(self):
        with pytest.raises(ValidationError):
            ItemEntry(
                no="1",  # str, not int
                item_name="テスト",
                component_type="TextInput",
                data_type="String",
            )

    def test_accepts_valid_int(self):
        item = ItemEntry(
            no=1,
            item_name="テスト",
            component_type="TextInput",
            data_type="String",
        )
        assert item.no == 1


@pytest.mark.unit
class TestRequiredFields:
    def test_cover_missing_required(self):
        with pytest.raises(ValidationError) as exc:
            Cover(phase="ED")  # missing project_name, screen_name_jp, etc.
        err = str(exc.value)
        assert "project_name" in err

    def test_common_header_missing_required(self):
        with pytest.raises(ValidationError):
            CommonHeader(system_name="TGC")  # missing many fields


@pytest.mark.unit
class TestEventEntry:
    def test_valid(self):
        e = EventEntry(
            no=1,
            event_kind="ボタン",
            event_name="検索",
            event_detail="DB照会",
        )
        assert e.event_kind == "ボタン"

    def test_invalid_event_kind(self):
        with pytest.raises(ValidationError):
            EventEntry(
                no=1,
                event_kind="BadEvent",
                event_name="X",
                event_detail="Y",
            )


@pytest.mark.unit
class TestFunctionEntry:
    def test_optional_remarks(self):
        f = FunctionEntry(
            no=1,
            func_name="検索",
            summary="概要",
            detail="詳細",
        )
        assert f.remarks is None


@pytest.mark.unit
class TestSqlEntry:
    def test_valid(self):
        s = SqlEntry(
            sql_id="SQL-001",
            sql_type="SELECT",
            used_by="検索処理",
            sql_text="SELECT * FROM MTB123_test",
        )
        assert s.sql_type == "SELECT"

    def test_invalid_sql_type(self):
        with pytest.raises(ValidationError):
            SqlEntry(
                sql_id="SQL-002",
                sql_type="TRUNCATE",  # not in enum
                used_by="X",
                sql_text="Y",
            )
