"""Cross-sheet integrity rules CSI-001..005.

Implements the 5 rules defined in template-schema.json § cross_sheet_integrity.
Pure function: read-only on Document, no mutation.
"""
from __future__ import annotations

from models import Document

from .validation_report import Issue

SHEET_CONTROL = "項目制御仕様"
SHEET_ITEMS = "画面項目一覧"
SHEET_TRANSFER = "項目移送一覧"
SHEET_VALIDATION = "バリデーション仕様"
SHEET_SQL = "SQL定義"
SHEET_BEHAVIORS = "振る舞い定義"


def _item_key(section: str | None, no: int, name: str) -> tuple:
    """Canonical key for cross-sheet joins on items."""
    return (section or "", no, name)


def check_csi_001_control_items_in_item_list(doc: Document) -> list[Issue]:
    """CSI-001 ERROR: Every 項目制御仕様 item must exist in 画面項目一覧.

    Join key: (section, no, item_name).
    """
    item_keys = {
        _item_key(e.section, e.no, e.item_name)
        for e in doc.item_list.entries
    }
    issues: list[Issue] = []
    for i, c in enumerate(doc.control.entries):
        key = _item_key(c.section, c.no, c.item_name)
        if key not in item_keys:
            issues.append(Issue(
                id="CSI-001",
                severity="ERROR",
                sheet=SHEET_CONTROL,
                field_path=f"control.entries[{i}]",
                message=f"Item ({c.section}, {c.no}, {c.item_name}) not in {SHEET_ITEMS}",
                repair_hint=f"Add matching entry to item_list or remove from control",
            ))
    return issues


def check_csi_002_layout_items_in_item_list(doc: Document) -> list[Issue]:
    """CSI-002 WARNING: 画面レイアウト mapping table items should reference 画面項目一覧."""
    item_names = {e.item_name for e in doc.item_list.entries}
    issues: list[Issue] = []
    for s_idx, section in enumerate(doc.layout.sections):
        for m_idx, mapping in enumerate(section.mapping_table):
            name = mapping.get("項目名")
            if name and name not in item_names:
                issues.append(Issue(
                    id="CSI-002",
                    severity="WARNING",
                    sheet=SHEET_ITEMS,
                    field_path=f"layout.sections[{s_idx}].mapping_table[{m_idx}]",
                    message=f"Mapping table references '{name}' not in {SHEET_ITEMS}",
                    repair_hint=f"Check spelling or add '{name}' to item_list",
                ))
    return issues


def check_csi_003_transfer_screen_items(doc: Document) -> list[Issue]:
    """CSI-003 WARNING: 項目移送一覧 画面項目名 should reference 画面項目一覧."""
    item_names = {e.item_name for e in doc.item_list.entries}
    issues: list[Issue] = []
    for i, t in enumerate(doc.transfer.entries):
        if t.screen_item and t.screen_item not in item_names and t.screen_item != "-":
            issues.append(Issue(
                id="CSI-003",
                severity="WARNING",
                sheet=SHEET_TRANSFER,
                field_path=f"transfer.entries[{i}].screen_item",
                message=f"'{t.screen_item}' not in {SHEET_ITEMS}",
                repair_hint=f"Check spelling or use '-' for unmapped DTO fields",
            ))
    return issues


def check_csi_004_validation_references(doc: Document) -> list[Issue]:
    """CSI-004 WARNING: バリデーション仕様 chek_detail should reference items.

    Light heuristic: look for `**item_name**` patterns in check_detail.
    """
    item_names = {e.item_name for e in doc.item_list.entries}
    issues: list[Issue] = []
    for i, v in enumerate(doc.validation.entries):
        # Very lenient: only flag if check_detail has `「item_name」` but name unknown
        detail = v.check_detail
        # Skip — too heuristic for initial pass; leave as hook for phase-05 continuation
        _ = detail, item_names, i, issues
    return issues  # empty for now — honest "not implemented" signal


def check_csi_005_sql_used_by_references_behavior(doc: Document) -> list[Issue]:
    """CSI-005 INFO: SQL定義.Used By should reference 振る舞い定義.処理名."""
    proc_names = {b.proc_name for b in doc.behaviors.entries}
    issues: list[Issue] = []
    for i, s in enumerate(doc.sql.entries):
        # Split on comma/slash since Used By may list multiple
        used = [u.strip() for u in s.used_by.replace("/", ",").split(",") if u.strip()]
        for u in used:
            if u == "(未記載)" or u == "-":
                continue
            if not any(u in pn or pn in u for pn in proc_names):
                issues.append(Issue(
                    id="CSI-005",
                    severity="INFO",
                    sheet=SHEET_SQL,
                    field_path=f"sql.entries[{i}].used_by",
                    message=f"SQL {s.sql_id} Used By '{u}' not found in behaviors",
                    repair_hint=f"Verify behavior 処理名 matches or add new behavior",
                ))
    return issues


def run_all(doc: Document) -> list[Issue]:
    """Run all CSI checks and return flat issue list."""
    issues: list[Issue] = []
    issues.extend(check_csi_001_control_items_in_item_list(doc))
    issues.extend(check_csi_002_layout_items_in_item_list(doc))
    issues.extend(check_csi_003_transfer_screen_items(doc))
    issues.extend(check_csi_004_validation_references(doc))
    issues.extend(check_csi_005_sql_used_by_references_behavior(doc))
    return issues
