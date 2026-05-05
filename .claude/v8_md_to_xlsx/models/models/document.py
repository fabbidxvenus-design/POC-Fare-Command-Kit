"""Top-level Document model — aggregates 8 core sheet models + 4 legacy extended.

This is the typed contract between parser → validator → injector.
v3.0: aligned with v7.1 reference (8 core sheets). Extended sheets
(function_spec, behaviors, sql, impl_notes) remain in the model for
parser backward compatibility but are NO LONGER written to xlsx.
"""
from __future__ import annotations

from .common import CommonHeader, StrictBase
from .sheets import (
    Behaviors,
    Control,
    Cover,
    Events,
    FunctionSpec,
    ImplNotes,
    ItemList,
    Layout,
    Revision,
    Sql,
    Transfer,
    Validation,
)

SCHEMA_VERSION = "3.0"


class Document(StrictBase):
    """Validated screen design document (画面設計書).

    Matches template-schema.json v3.0 (8-sheet format). Strict mode +
    extra='forbid' so typos/wrong types surface immediately.

    Legacy extended sheets (function_spec, behaviors, sql, impl_notes) have
    defaults so older code can still populate them for internal reference,
    but the injector won't write them to xlsx output per v3.0 convention.
    """
    schema_version: str = SCHEMA_VERSION
    header: CommonHeader
    cover: Cover
    revision: Revision
    layout: Layout
    item_list: ItemList
    control: Control
    transfer: Transfer
    events: Events
    validation: Validation
    # Legacy extended sheets — kept for backward compat, NOT written to xlsx
    function_spec: FunctionSpec = FunctionSpec()
    behaviors: Behaviors = Behaviors()
    sql: Sql = Sql()
    impl_notes: ImplNotes = ImplNotes()
