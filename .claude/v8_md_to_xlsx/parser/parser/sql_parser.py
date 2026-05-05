"""SQL parser — extracts SQL-xxx code blocks with their metadata.

Structure:
    #### SQL-001: Description
    - **Type**: SELECT
    - **Used by**: 検索処理
    ```sql
    SELECT * FROM MTB123
    ```
"""
from __future__ import annotations

import re
from typing import Any

from .section_extractor import find_section_range

_HEADER_PATTERN = re.compile(r"^####\s+(SQL-\d+)[:：]?\s*(.*)$")


def parse_sql_definitions(lines: list[str]) -> list[dict[str, Any]]:
    """Return list of SQL def dicts: {sql_id, sql_type, used_by, sql_text}.

    Tolerates missing Type/Used by (fills with defaults for validator to flag).
    """
    start, end = find_section_range(lines, "SQL定義")
    if start == end == 0:
        return []

    results: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    in_sql_block = False
    sql_buffer: list[str] = []

    def _flush():
        nonlocal current, sql_buffer
        if current is None:
            return
        current["sql_text"] = "\n".join(sql_buffer).strip() or "/* missing SQL */"
        # Fill required defaults
        current.setdefault("sql_type", "SELECT")
        current.setdefault("used_by", "(未記載)")
        results.append(current)
        sql_buffer = []

    for line in lines[start:end]:
        m = _HEADER_PATTERN.match(line)
        if m:
            _flush()
            current = {
                "sql_id": m.group(1),
                "sql_type": None,
                "used_by": None,
                "sql_text": "",
            }
            in_sql_block = False
        elif current is not None:
            if line.startswith("- **Type**"):
                current["sql_type"] = line.split(":", 1)[-1].strip().upper()
            elif line.startswith("- **Used by**"):
                current["used_by"] = line.split(":", 1)[-1].strip()
            elif line.strip().startswith("```sql"):
                in_sql_block = True
            elif line.strip() == "```" and in_sql_block:
                in_sql_block = False
            elif in_sql_block:
                sql_buffer.append(line)

    _flush()
    return results
