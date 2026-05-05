"""Metadata parser — extracts 表紙 (cover) and common header fields.

Looks for `- **Key**: value` patterns in the 表紙 section.
"""
from __future__ import annotations

import re
from typing import Any

from .section_extractor import find_section_range

_KV_PATTERN = re.compile(r"^\s*-\s+\*\*([^*]+?)\*\*\s*[::]\s*(.*)$")


def parse_cover_metadata(lines: list[str]) -> dict[str, Any]:
    """Parse `## 表紙` bullet list: `- **Key**: value` → dict.

    Returns a dict with normalized keys. Unknown keys are kept verbatim.
    """
    start, end = find_section_range(lines, "表紙")
    if start == end == 0:
        return {}
    meta: dict[str, Any] = {}
    for line in lines[start:end]:
        m = _KV_PATTERN.match(line)
        if m:
            key = m.group(1).strip()
            value = m.group(2).strip()
            meta[key] = value
    return meta


# Key normalization: JP label → Pydantic field name
_KEY_MAP = {
    "システム名": "system_name",
    "機能名": "function_name",
    "画面ID": "screen_id",
    "画面名": "screen_name_jp",
    "画面物理名": "screen_name_physical",
    "バージョン": "version",
    "作成者": "author",
    "作成日": "created_date",
    "年月日": "created_date",
    "更新者": "updater",
    "更新日": "updated_date",
    "工程": "phase",
    "分類": "category",
    "サブシステム": "subsystem_name",
    "文書管理NO": "document_no",
    "プロジェクト": "project_name",
}


def normalize_cover_keys(meta: dict[str, Any]) -> dict[str, Any]:
    """Translate JP-labeled keys to Pydantic field names."""
    return {_KEY_MAP.get(k, k): v for k, v in meta.items()}
