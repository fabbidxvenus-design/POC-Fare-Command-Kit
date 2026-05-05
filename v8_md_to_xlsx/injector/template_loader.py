"""Template loader — loads template.xlsx and builds workbook context.

WorkbookContext bundles the loaded workbook + NR index + merge snapshots.
Downstream writers use WorkbookContext instead of the raw Workbook.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.workbook.workbook import Workbook

from .named_range_resolver import NRIndex, build_nr_index


@dataclass
class WorkbookContext:
    wb: Workbook
    nr_index: NRIndex
    template_path: Path
    # Per-sheet initial merge count (for delta tracking)
    initial_merges: dict[str, int] = field(default_factory=dict)
    # Track rows added per sheet (for post-validator diff-exclude)
    added_rows: dict[str, int] = field(default_factory=dict)


def load_template(path: Path) -> WorkbookContext:
    """Load template.xlsx into a WorkbookContext.

    Raises FileNotFoundError if path missing.
    Raises ValueError if NR index is empty (template not upgraded).
    """
    if not path.exists():
        raise FileNotFoundError(path)
    wb = load_workbook(path, keep_vba=False)
    nr_index = build_nr_index(wb)
    if not nr_index:
        raise ValueError(
            f"Template {path} has no Named Ranges. "
            f"Run build-template-v2.py first (phase 01)."
        )
    merges = {s: len(wb[s].merged_cells.ranges) for s in wb.sheetnames}
    return WorkbookContext(
        wb=wb,
        nr_index=nr_index,
        template_path=path,
        initial_merges=merges,
    )
