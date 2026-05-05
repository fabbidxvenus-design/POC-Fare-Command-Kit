"""11 Literal type aliases mirroring enum blocks in template-schema.json.

Use `Literal[...]` instead of Python `Enum` — Pydantic handles them natively
in strict mode and JSON round-trips as strings (enum values would need
`use_enum_values=True` config). Literal keeps things simple.

If schema adds a new enum value, update the corresponding Literal here and
run `.venv/bin/python -m pytest tests/unit/test_models/test_enums.py` to confirm.
"""
from __future__ import annotations

from typing import Literal

ComponentType = Literal[
    "TextInput", "TextArea", "NumberInput", "DatePicker",
    "DropDownList", "CAutoCompleteComboBox", "CRadioButton", "CCheckBox",
    "CMultiSelector", "GridColumn", "Label", "Button",
    "Link", "Image", "Panel", "Tab",
]

DataType = Literal[
    "String", "Integer", "Long", "Double", "BigDecimal",
    "Date", "DateTime", "Boolean", "CodeMgrModel", "List",
    "ArrayCollection", "Object",
]

IoType = Literal["I", "O", "I/O", "-"]

DisplayMark = Literal["〇", "×", "△", "-"]

# RequiredMark allows empty string / null in schema; represented as Optional[Literal]
RequiredMark = Literal["〇", ""]

ValidationKind = Literal[
    "必須チェック", "存在チェック", "ドメインチェック", "業務チェック",
    "桁数チェック", "フォーマットチェック", "範囲チェック", "整合性チェック",
    "排他チェック", "システムエラー",
]

MessageSeverity = Literal["Error", "Warning", "Info"]

EventType = Literal[
    "ボタン", "行選択", "行クリック", "セル編集", "ドロップダウン",
    "テキスト入力", "ラジオボタン", "チェックボックス", "ロード",
    "アンロード", "タイマー", "キーボード",
    "ダブルクリック", "フィールド変更",
]

SqlType = Literal["SELECT", "INSERT", "UPDATE", "DELETE", "EXEC", "MERGE", "WITH"]

ImplCategory = Literal[
    "技術", "仕様", "制約", "リスク", "移行",
    "パフォーマンス", "セキュリティ", "その他",
]

ImplStatus = Literal["未着手", "調査中", "設計中", "実装中", "完了", "保留", "-"]
