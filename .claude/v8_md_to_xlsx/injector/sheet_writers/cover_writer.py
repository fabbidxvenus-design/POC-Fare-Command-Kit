"""Cover page (表紙) writer."""
from __future__ import annotations

from models.sheets import Cover

from ..named_range_resolver import set_by_name
from ..template_loader import WorkbookContext


def write_cover(ctx: WorkbookContext, cover: Cover) -> None:
    """Write Cover fields to NR_COVER_* Named Range targets."""
    set_by_name(ctx.wb, ctx.nr_index, "NR_COVER_PROJECT_NAME", cover.project_name)
    set_by_name(ctx.wb, ctx.nr_index, "NR_COVER_PHASE", cover.phase)
    set_by_name(ctx.wb, ctx.nr_index, "NR_COVER_SCREEN_NAME_JP", cover.screen_name_jp)
    set_by_name(ctx.wb, ctx.nr_index, "NR_COVER_DOCUMENT_NO", cover.document_no)
    set_by_name(ctx.wb, ctx.nr_index, "NR_COVER_VERSION", cover.version)
