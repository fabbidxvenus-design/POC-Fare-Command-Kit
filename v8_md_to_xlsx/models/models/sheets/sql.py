"""SQL definition (SQL定義) model — extended sheet."""
from __future__ import annotations

from ..common import StrictBase
from ..enums import SqlType


class SqlEntry(StrictBase):
    sql_id: str  # SQL-001 format
    sql_type: SqlType
    used_by: str  # references 振る舞い定義.処理名
    sql_text: str  # raw SQL code block


class Sql(StrictBase):
    entries: list[SqlEntry] = []
