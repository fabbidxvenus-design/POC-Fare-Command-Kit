"""Screen item list (画面項目一覧) model — the most field-rich sheet."""
from __future__ import annotations

from ..common import StrictBase
from ..enums import ComponentType, DataType, IoType, RequiredMark


class ItemEntry(StrictBase):
    """One row in 画面項目一覧 corresponding to a UI field."""
    section: str | None = None  # 検索条件 | 一覧グリッド | 編集フォーム | etc.
    no: int
    item_name: str  # 画面項目名
    component_id: str | None = None  # 項目ID (e.g., textInputNinuCd, frontsystem2)
    grid: str | None = None  # 〇/×/△ as plain string (display_mark enum)
    db_table: str | None = None  # MTB123_SomeTable | - | (join)
    db_col: str | None = None  # camelCase property name
    component_type: ComponentType
    data_type: DataType
    length: str | None = None  # 桁数 (can be "-" or integer string)
    decimal: str | None = None  # 小数桁
    required_search: RequiredMark | None = None  # 必須-検
    required_insert: RequiredMark | None = None  # 必須-登
    required_update: RequiredMark | None = None  # 必須-訂
    required_delete: RequiredMark | None = None  # 必須-削
    io: IoType | None = None
    default_value: str | None = None
    display_format: str | None = None
    validation: str | None = None  # バリデーション (used for Control sheet remarks)
    remarks: str | None = None


class ItemList(StrictBase):
    entries: list[ItemEntry] = []
