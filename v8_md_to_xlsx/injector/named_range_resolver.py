"""Resolve Named Range name → (sheet_name, coordinate) tuple.

The injector NEVER hardcodes cell addresses. All writes go through a NR
resolver so that template.xlsx can be restructured without touching code.
"""
from __future__ import annotations

from openpyxl.workbook.workbook import Workbook

# Cache: (sheet, coord) per NR name
NRIndex = dict[str, tuple[str, str]]


def build_nr_index(wb: Workbook) -> NRIndex:
    """Walk all workbook-scoped DefinedNames and produce {NR_NAME: (sheet, coord)}."""
    index: NRIndex = {}
    for name, defined in wb.defined_names.items():
        attr = defined.attr_text or ""
        if "!" not in attr:
            continue
        sheet_part, coord_part = attr.split("!", 1)
        sheet = sheet_part.strip("'\"")
        # Strip $ markers and range (take first cell if :)
        coord = coord_part.replace("$", "").split(":")[0]
        index[name] = (sheet, coord)
    return index


def resolve(index: NRIndex, nr_name: str) -> tuple[str, str]:
    """Look up a NR name. Raises KeyError with a helpful message if missing."""
    if nr_name not in index:
        raise KeyError(
            f"Named Range '{nr_name}' not found. Available: "
            f"{sorted(index.keys())[:10]}..."
        )
    return index[nr_name]


def set_by_name(wb: Workbook, index: NRIndex, nr_name: str, value: object) -> None:
    """Write a value to the cell addressed by a Named Range."""
    sheet, coord = resolve(index, nr_name)
    wb[sheet][coord] = value
