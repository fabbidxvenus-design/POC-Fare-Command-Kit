"""Top-level MD parser orchestrator.

Reads a `*-基本設計_v2.md` file and returns a validated Document + warnings.
Composes the 8 focused parser modules.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from models import Document
from models.common import CommonHeader
from models.sheets import (
    Behaviors,
    BehaviorEntry,
    Control,
    ControlItem,
    Cover,
    Events,
    EventEntry,
    FunctionSpec,
    ImplNotes,
    ImplNoteEntry,
    ItemEntry,
    ItemList,
    Layout,
    LayoutSection,
    Revision,
    Sql,
    SqlEntry,
    Transfer,
    TransferEntry,
    Validation,
    ValidationEntry,
)

from .behavior_parser import parse_behaviors
from .data_tables_parser import (
    derive_control_from_items,
    parse_events_table,
    parse_item_list_tables,
    parse_transfer_table,
    parse_validation_table,
)
from .impl_notes_parser import parse_impl_notes
from .layout_parser import parse_layout_section
from .metadata_parser import normalize_cover_keys, parse_cover_metadata
from .normalizers import normalize_text
from .sql_parser import parse_sql_definitions

MAX_FILE_SIZE = 1024 * 1024  # 1 MB — reject larger files (DOS prevention)


@dataclass
class ParseWarning:
    kind: str  # "MISSING_SECTION" | "EMPTY_SECTION" | "MALFORMED_ROW"
    message: str
    context: str | None = None


def parse_md(md_path: Path) -> tuple[Document, list[ParseWarning]]:
    """Parse an MD file into a Document + warnings list.

    The parser is defensive: missing sections produce warnings, not errors.
    The validator (phase-05) decides whether warnings escalate to errors.
    """
    warnings: list[ParseWarning] = []

    if not md_path.exists():
        raise FileNotFoundError(md_path)
    size = md_path.stat().st_size
    if size > MAX_FILE_SIZE:
        raise ValueError(f"MD file too large ({size} bytes > {MAX_FILE_SIZE})")

    raw = md_path.read_text(encoding="utf-8-sig")
    text = normalize_text(raw)
    lines = text.split("\n")

    # --- Metadata ------------------------------------------------------------
    cover_meta = normalize_cover_keys(parse_cover_metadata(lines))
    if not cover_meta:
        warnings.append(ParseWarning(kind="MISSING_SECTION",
                                     message="表紙 section not found or empty"))

    # --- Header field normalization -----------------------------------------
    # system_name: strip （...） suffix (e.g. "JIGS-TMS（住宅配送システム）" → "JIGS-TMS")
    raw_system = cover_meta.get("system_name") or "(未記載)"
    system_name = re.sub(r"（[^）]*）$", "", raw_system).strip() or raw_system

    # author: FARE tool name → Fabbi (tool is the generator, Fabbi is the author)
    raw_author = cover_meta.get("author") or ""
    author = "Fabbi" if "FARE" in raw_author else (raw_author or "Fabbi")

    # created_date: normalize to YYYY-MM-DD (MD may use / or -)
    raw_date = cover_meta.get("created_date") or ""
    created_date = raw_date.replace("/", "-") if raw_date else "2026-04-09"

    # screen_name_physical: derive from filename if not in MD
    screen_name_physical = cover_meta.get("screen_name_physical") or (
        md_path.name.split("-")[0] if "-" in md_path.name else md_path.stem
    )

    header = CommonHeader(
        system_name=system_name,
        subsystem_name=cover_meta.get("subsystem_name") or "-",
        phase=cover_meta.get("phase") or "ED:外部設計",
        screen_name_jp=cover_meta.get("screen_name_jp") or cover_meta.get("function_name") or "(未記載)",
        screen_name_physical=screen_name_physical,
        category=cover_meta.get("category") or "画面",
        author=author,
        updater=cover_meta.get("updater") or "Fabbi",
        created_date=created_date,
        updated_date=cover_meta.get("updated_date"),
        version=str(cover_meta.get("version") or "1.00"),
        screen_id=cover_meta.get("screen_id") or "(未記載)",
    )

    cover = Cover(
        project_name=cover_meta.get("project_name") or "JIGS-TMS",
        phase=header.phase,
        screen_name_jp=header.screen_name_jp,
        document_no=cover_meta.get("document_no") or header.screen_id,
        version=header.version,
    )

    # --- Revision (minimal — real implementation in phase-04 continuation) ----
    revision = Revision(entries=[])  # parser fills later

    # --- Layout --------------------------------------------------------------
    layout_data = parse_layout_section(lines)
    layout_sections = [
        LayoutSection(
            id=s["id"],
            name=s["name"],
            overview_text=s.get("overview_text"),
            screenshot_path=s.get("screenshot_path"),
            mapping_table=s.get("mapping_table", []),
        )
        for s in layout_data["sections"]
    ]
    layout = Layout(
        overview_summary=layout_data["overview_summary"],
        sections=layout_sections,
        purpose=layout_data.get("purpose"),
        screen_type=layout_data.get("screen_type"),
        functions=layout_data.get("functions", []),
        business_rules=layout_data.get("business_rules", []),
        screen_composition=layout_data.get("screen_composition", []),
        screen_transitions=layout_data.get("screen_transitions", []),
    )

    # --- ItemList (parsed from #### subsections under 1.4 表示項目) -----------
    item_raw = parse_item_list_tables(lines)
    item_entries: list[ItemEntry] = []
    for row in item_raw:
        try:
            item_entries.append(ItemEntry(**row))
        except Exception as exc:  # noqa: BLE001
            warnings.append(ParseWarning(
                kind="MALFORMED_ROW",
                message=f"ItemEntry rejected: {exc}",
                context=str(row)[:200],
            ))
    item_list = ItemList(entries=item_entries)

    # --- Control (derived from item_list) ------------------------------------
    ctrl_raw = derive_control_from_items(item_raw)
    control_items: list[ControlItem] = []
    for row in ctrl_raw:
        try:
            control_items.append(ControlItem(**row))
        except Exception as exc:  # noqa: BLE001
            warnings.append(ParseWarning(
                kind="MALFORMED_ROW",
                message=f"ControlItem rejected: {exc}",
                context=str(row)[:200],
            ))
    control = Control(entries=control_items)

    # --- Transfer (1.8 データマッピング) --------------------------------------
    transfer_raw = parse_transfer_table(lines, item_entries=item_raw)
    transfer_entries: list[TransferEntry] = []
    for row in transfer_raw:
        try:
            transfer_entries.append(TransferEntry(**row))
        except Exception as exc:  # noqa: BLE001
            warnings.append(ParseWarning(
                kind="MALFORMED_ROW",
                message=f"TransferEntry rejected: {exc}",
                context=str(row)[:200],
            ))
    transfer = Transfer(entries=transfer_entries)

    # --- Events (1.6 イベント一覧) --------------------------------------------
    # Parse business rules first for rich remarks generation
    from .data_tables_parser import _parse_business_rules
    business_rules = _parse_business_rules(lines)
    
    events_raw = parse_events_table(lines, business_rules=business_rules)
    event_entries: list[EventEntry] = []
    for row in events_raw:
        try:
            event_entries.append(EventEntry(**row))
        except Exception as exc:  # noqa: BLE001
            warnings.append(ParseWarning(
                kind="MALFORMED_ROW",
                message=f"EventEntry rejected: {exc}",
                context=str(row)[:200],
            ))
    events = Events(entries=event_entries)

    # --- Validation (1.10 エラーメッセージ) -----------------------------------
    val_raw = parse_validation_table(lines)
    val_entries: list[ValidationEntry] = []
    for row in val_raw:
        try:
            val_entries.append(ValidationEntry(**row))
        except Exception as exc:  # noqa: BLE001
            warnings.append(ParseWarning(
                kind="MALFORMED_ROW",
                message=f"ValidationEntry rejected: {exc}",
                context=str(row)[:200],
            ))
    validation = Validation(entries=val_entries)

    function_spec = FunctionSpec(entries=[])  # not written in v3.0

    # --- Behaviors -----------------------------------------------------------
    beh_data = parse_behaviors(lines)
    behaviors = Behaviors(entries=[BehaviorEntry(**b) for b in beh_data])
    if not beh_data:
        warnings.append(ParseWarning(kind="EMPTY_SECTION",
                                     message="振る舞い定義 had no subsections"))

    # --- SQL -----------------------------------------------------------------
    sql_data = parse_sql_definitions(lines)
    sql_entries: list[SqlEntry] = []
    for s in sql_data:
        try:
            sql_entries.append(SqlEntry(**s))
        except Exception as exc:  # noqa: BLE001 — tolerate bad rows
            warnings.append(ParseWarning(
                kind="MALFORMED_ROW",
                message=f"SQL entry rejected: {exc}",
                context=str(s),
            ))
    sql = Sql(entries=sql_entries)

    # --- Impl notes ----------------------------------------------------------
    notes_data = parse_impl_notes(lines)
    note_entries: list[ImplNoteEntry] = []
    for n in notes_data:
        try:
            note_entries.append(ImplNoteEntry(**n))
        except Exception as exc:  # noqa: BLE001
            warnings.append(ParseWarning(
                kind="MALFORMED_ROW",
                message=f"Impl note rejected: {exc}",
                context=str(n),
            ))
    impl_notes = ImplNotes(entries=note_entries)

    document = Document(
        header=header,
        cover=cover,
        revision=revision,
        layout=layout,
        item_list=item_list,
        control=control,
        transfer=transfer,
        events=events,
        validation=validation,
        function_spec=function_spec,
        behaviors=behaviors,
        sql=sql,
        impl_notes=impl_notes,
    )
    return document, warnings
