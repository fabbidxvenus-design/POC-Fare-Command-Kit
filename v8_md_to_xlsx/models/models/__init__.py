"""Pydantic v2 strict models for TDC 画面設計書.

Generated manually from `docs-template/template-schema.json`. Re-run manually
if schema changes. Strict mode enabled everywhere — no silent type coercion.
"""
from __future__ import annotations

from .document import Document
from .enums import (
    ComponentType,
    DataType,
    DisplayMark,
    EventType,
    ImplCategory,
    ImplStatus,
    IoType,
    MessageSeverity,
    RequiredMark,
    SqlType,
    ValidationKind,
)

__all__ = [
    "Document",
    "ComponentType",
    "DataType",
    "DisplayMark",
    "EventType",
    "ImplCategory",
    "ImplStatus",
    "IoType",
    "MessageSeverity",
    "RequiredMark",
    "SqlType",
    "ValidationKind",
]
