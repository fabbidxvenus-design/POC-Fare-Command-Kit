"""Function spec (機能仕様) model — extended sheet."""
from __future__ import annotations

from ..common import StrictBase


class FunctionEntry(StrictBase):
    no: int
    func_name: str
    summary: str
    detail: str
    remarks: str | None = None


class FunctionSpec(StrictBase):
    entries: list[FunctionEntry] = []
