"""バリデーション仕様 (Validation Spec) writer."""
from __future__ import annotations

from models.sheets import Validation, ValidationEntry

from ._table_section_helper import write_table_section
from ..template_loader import WorkbookContext

# v7.1 column positions
VALIDATION_COLS = {
    "no": "A",                  # A:F
    "kind": "G",                # G:J
    "check_summary": "K",       # K:T
    "check_detail": "U",        # U:AH
    "message_severity": "AI",   # AI:AL
    "message_id": "AM",         # AM:AT
    "remarks": "AU",            # AU:BI
}


def _extract(entry: ValidationEntry) -> dict:
    return {
        "no": entry.no,
        "kind": entry.kind,
        "check_summary": entry.check_summary,
        "check_detail": entry.check_detail,
        "message_severity": entry.message_severity,
        "message_id": entry.message_id,
        "remarks": entry.remarks,
    }


def write_validation(ctx: WorkbookContext, validation: Validation) -> None:
    write_table_section(
        ctx=ctx,
        nr_name="NR_VALIDATION_TABLE_START",
        entries=validation.entries,
        col_map=VALIDATION_COLS,
        value_extractor=_extract,
        max_col=61,
    )
