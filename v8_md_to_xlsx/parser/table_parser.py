"""Markdown table parser — converts `| a | b |` rows into list of dicts.

Handles:
- Multiple tables in same line block
- HTML entities via html.unescape
- Escaped pipe `\\|` inside cells
- Separator rows (---|---) skipped
"""
from __future__ import annotations

import html as _html


def parse_md_tables(lines: list[str]) -> list[list[dict[str, str]]]:
    """Parse all markdown tables in a line block.

    Returns list of tables; each table is a list of {header_name: cell_value}.
    """
    tables: list[list[dict[str, str]]] = []
    current: list[dict[str, str]] = []
    headers: list[str] = []

    for line in lines:
        stripped = line.lstrip()
        if stripped.startswith("|") and "|" in stripped[1:]:
            cells = _split_row_cells(stripped)
            if _is_separator(cells):
                continue
            if not headers:
                headers = cells
            elif len(cells) >= len(headers):
                # Trim cells to header count, ignore extras
                row = {h: cells[i] for i, h in enumerate(headers)}
                current.append(row)
        elif current and not stripped.startswith("|"):
            tables.append(current)
            current = []
            headers = []

    if current:
        tables.append(current)
    return tables


def _split_row_cells(line: str) -> list[str]:
    """Split a table row by `|`, respecting escaped `\\|`. Trim leading/trailing |."""
    # Replace escaped pipe temporarily with a token
    marker = "\x00ESCAPED_PIPE\x00"
    tmp = line.replace("\\|", marker)
    parts = tmp.split("|")
    # Remove empty leading / trailing from outer pipes
    if parts and not parts[0].strip():
        parts = parts[1:]
    if parts and not parts[-1].strip():
        parts = parts[:-1]
    cells = [_html.unescape(c.strip().replace(marker, "|")) for c in parts]
    return cells


def _is_separator(cells: list[str]) -> bool:
    """Return True if all cells look like `---`, `:---:`, or empty."""
    if not cells:
        return True
    for c in cells:
        if not c:
            continue
        if not all(ch in "-: " for ch in c):
            return False
    return True
