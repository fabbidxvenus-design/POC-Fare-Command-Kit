"""Audit helper — inspect template.xlsx state + assert safety pre-conditions.

Reused by build-template-v2.py and test helpers (phase-02 xlsx_differ).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from openpyxl import load_workbook
from openpyxl.workbook.workbook import Workbook


@dataclass
class SheetAudit:
    name: str
    max_row: int
    max_col: int
    merges: int
    images: int
    cf_rules: int


@dataclass
class TemplateAudit:
    path: str
    sheets: list[SheetAudit] = field(default_factory=list)
    total_merges: int = 0
    total_images: int = 0
    total_cf: int = 0
    defined_names: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "sheets": [s.__dict__ for s in self.sheets],
            "total_merges": self.total_merges,
            "total_images": self.total_images,
            "total_cf": self.total_cf,
            "defined_names": self.defined_names,
        }


def audit_workbook(wb: Workbook, path: str = "") -> TemplateAudit:
    """Walk a loaded workbook and collect structural stats."""
    audit = TemplateAudit(path=path, defined_names=list(wb.defined_names))
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        merges = len(ws.merged_cells.ranges)
        images = len(ws._images) if hasattr(ws, "_images") else 0
        cf_rules = 0
        if ws.conditional_formatting is not None:
            try:
                cf_rules = len(list(ws.conditional_formatting._cf_rules))
            except Exception:  # noqa: BLE001 — openpyxl internals
                cf_rules = 0
        audit.sheets.append(
            SheetAudit(
                name=sheet_name,
                max_row=ws.max_row,
                max_col=ws.max_column,
                merges=merges,
                images=images,
                cf_rules=cf_rules,
            )
        )
        audit.total_merges += merges
        audit.total_images += images
        audit.total_cf += cf_rules
    return audit


def audit_path(path: str | Path) -> TemplateAudit:
    """Load a .xlsx file and audit it. Accepts Path or str."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(p)
    if p.suffix.lower() not in {".xlsx", ".xlsm"}:
        raise ValueError(f"Unsupported extension: {p.suffix}")
    wb = load_workbook(p, keep_vba=False)
    return audit_workbook(wb, path=str(p))


def assert_no_cf(audit: TemplateAudit) -> None:
    """Fail fast if template has conditional formatting rules.

    openpyxl load+save can corrupt CF rules — v6 injector cannot tolerate this.
    Phase-01 assertion: if any CF rule exists, human must remove it first.
    """
    if audit.total_cf > 0:
        offenders = [s.name for s in audit.sheets if s.cf_rules > 0]
        raise RuntimeError(
            f"Template has {audit.total_cf} conditional formatting rules on sheets "
            f"{offenders}. Remove CF before running template upgrade."
        )
