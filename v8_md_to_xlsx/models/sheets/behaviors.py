"""Behavior definition (振る舞い定義) model — extended sheet."""
from __future__ import annotations

from ..common import StrictBase


class BehaviorEntry(StrictBase):
    """One processing scenario with client + server flow."""
    no: int
    proc_name: str  # 処理名
    scenario: str | None = None  # Given/When/Then style
    client_flow: str  # 処理フロー (numbered steps)
    server_proc: str | None = None  # サーバーサイド処理
    remarks: str | None = None


class Behaviors(StrictBase):
    entries: list[BehaviorEntry] = []
