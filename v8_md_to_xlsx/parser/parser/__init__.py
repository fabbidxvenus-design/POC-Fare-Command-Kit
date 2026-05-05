"""MD parser — converts 基本設計_v2.md files into validated Document models.

Public API:
    parse_md(path: Path) -> tuple[Document, list[ParseWarning]]
"""
from __future__ import annotations

from .md_parser import ParseWarning, parse_md

__all__ = ["parse_md", "ParseWarning"]
