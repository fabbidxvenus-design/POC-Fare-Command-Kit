"""Tests for Literal enum types in models/enums.py.

Each enum must:
1. Accept all schema values
2. Reject invalid values when used inside a Pydantic strict model
3. Cover every value defined in template-schema.json
"""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from models.common import StrictBase
from models.enums import (
    ComponentType,
    DataType,
    DisplayMark,
    EventType,
    ImplCategory,
    ImplStatus,
    IoType,
    MessageSeverity,
    SqlType,
    ValidationKind,
)


class _EnumHolder(StrictBase):
    """Wrapper so we can test each Literal via Pydantic strict validation."""
    component: ComponentType | None = None
    data_type: DataType | None = None
    io: IoType | None = None
    display: DisplayMark | None = None
    validation_kind: ValidationKind | None = None
    severity: MessageSeverity | None = None
    event_kind: EventType | None = None
    sql_type: SqlType | None = None
    category: ImplCategory | None = None
    status: ImplStatus | None = None


@pytest.mark.unit
class TestComponentType:
    def test_valid_values(self):
        for v in ("TextInput", "GridColumn", "CRadioButton", "Tab"):
            assert _EnumHolder(component=v).component == v

    def test_rejects_invalid(self):
        with pytest.raises(ValidationError):
            _EnumHolder(component="BogusType")


@pytest.mark.unit
class TestDataType:
    def test_valid_values(self):
        for v in ("String", "Integer", "Date", "CodeMgrModel"):
            assert _EnumHolder(data_type=v).data_type == v

    def test_rejects_invalid(self):
        with pytest.raises(ValidationError):
            _EnumHolder(data_type="Float")  # not in enum


@pytest.mark.unit
class TestIoType:
    def test_valid(self):
        for v in ("I", "O", "I/O", "-"):
            assert _EnumHolder(io=v).io == v

    def test_rejects_lowercase(self):
        with pytest.raises(ValidationError):
            _EnumHolder(io="i")


@pytest.mark.unit
class TestDisplayMark:
    def test_valid(self):
        for v in ("〇", "×", "△", "-"):
            assert _EnumHolder(display=v).display == v

    def test_rejects_latin_o(self):
        with pytest.raises(ValidationError):
            _EnumHolder(display="O")


@pytest.mark.unit
class TestValidationKind:
    def test_valid(self):
        assert _EnumHolder(validation_kind="必須チェック").validation_kind == "必須チェック"

    def test_rejects_english(self):
        with pytest.raises(ValidationError):
            _EnumHolder(validation_kind="required_check")


@pytest.mark.unit
class TestMessageSeverity:
    def test_valid(self):
        for v in ("Error", "Warning", "Info"):
            assert _EnumHolder(severity=v).severity == v

    def test_rejects_lowercase(self):
        with pytest.raises(ValidationError):
            _EnumHolder(severity="error")


@pytest.mark.unit
class TestEventType:
    def test_valid(self):
        for v in ("ボタン", "行選択", "キーボード"):
            assert _EnumHolder(event_kind=v).event_kind == v


@pytest.mark.unit
class TestSqlType:
    def test_valid(self):
        for v in ("SELECT", "INSERT", "UPDATE", "DELETE", "MERGE"):
            assert _EnumHolder(sql_type=v).sql_type == v


@pytest.mark.unit
class TestImplCategory:
    def test_valid(self):
        for v in ("技術", "仕様", "リスク", "その他"):
            assert _EnumHolder(category=v).category == v


@pytest.mark.unit
class TestImplStatus:
    def test_valid(self):
        for v in ("未着手", "実装中", "完了"):
            assert _EnumHolder(status=v).status == v


@pytest.mark.unit
def test_schema_enums_match_models(schema_json):
    """Schema JSON enum values must be a subset of model Literals.

    Catches drift between schema SoT and Python types.
    """
    from typing import get_args
    enum_map = {
        "component_type": ComponentType,
        "data_type": DataType,
        "io_type": IoType,
        "display_mark": DisplayMark,
        "validation_kind": ValidationKind,
        "message_severity": MessageSeverity,
        "event_type": EventType,
        "sql_type": SqlType,
        "impl_category": ImplCategory,
        "impl_status": ImplStatus,
    }
    for name, lit in enum_map.items():
        schema_values = set(schema_json["enums"][name]["values"])
        model_values = set(get_args(lit))
        missing = schema_values - model_values
        assert not missing, (
            f"Enum {name}: schema has {sorted(missing)} not in model Literal"
        )
