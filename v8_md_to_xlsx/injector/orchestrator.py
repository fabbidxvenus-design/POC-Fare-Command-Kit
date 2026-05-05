"""Top-level injector orchestrator — puts Document into template.xlsx.

v3.0 (v7.1 reference): 9 writers for 8 core sheets (common header writes
across all sheets, so it counts as a pass not a sheet). Extended sheets
(機能仕様, 振る舞い定義, SQL定義, 実装ノート) removed from deliverable.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from models import Document

from .image_embedder import embed_layout_screenshots
from .sheet_writers import (
    append_business_detail_tables,
    write_common_header,
    write_control,
    write_cover,
    write_events,
    write_item_list,
    write_layout,
    write_revision,
    write_transfer,
    write_validation,
)
from .template_loader import load_template


@dataclass
class InjectorReport:
    """Summary of what the injector did — consumed by phase-07 post-validator."""
    output_path: Path
    sheets_written: list[str] = field(default_factory=list)
    added_rows: dict[str, int] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


def inject(
    document: Document,
    template_path: Path,
    output_path: Path,
    images: dict[str, Path] | None = None,
    screen_dir: Path | None = None,
) -> InjectorReport:
    """Inject a Document into template.xlsx and save to output_path.

    Args:
        document: validated Document model
        template_path: path to upgraded template.xlsx (phase 01 output)
        output_path: destination for the generated xlsx
        images: reserved for future cross-sheet image maps (not used yet)
        screen_dir: optional directory containing S*.png screenshots for the
            画面レイアウト sheet. If provided, images are re-injected via
            TwoCellAnchor (openpyxl drops them on load; must re-add).

    Returns:
        InjectorReport describing the operations performed.
    """
    ctx = load_template(template_path)
    report = InjectorReport(output_path=output_path)

    # 1. Common header on every sheet (rows 1-2)
    write_common_header(ctx.wb, document.header)

    # 2. Cover page
    write_cover(ctx, document.cover)
    report.sheets_written.append("表紙")

    # 3. Revision history
    write_revision(ctx, document.revision)
    report.sheets_written.append("改訂履歴")

    # 4. Screen layout (S0 overview blocks + S1+ per-section mapping tables)
    # Pass item_list so writer can iterate sections for S1+ blocks.
    section_anchors = write_layout(ctx, document.layout, document.item_list)
    report.sheets_written.append("画面レイアウト")

    # 5. Screen item list (most field-rich — 18 columns)
    write_item_list(ctx, document.item_list)
    report.sheets_written.append("画面項目一覧")

    # 6. Item control spec
    write_control(ctx, document.control)
    report.sheets_written.append("項目制御仕様")

    # 7. Item transfer list
    write_transfer(ctx, document.transfer)
    report.sheets_written.append("項目移送一覧")

    # 8. Event list
    write_events(ctx, document.events)
    report.sheets_written.append("イベント一覧")

    # 9. Validation spec
    write_validation(ctx, document.validation)
    report.sheets_written.append("バリデーション仕様")

    # 10. Embed screenshots into 画面レイアウト (openpyxl drops on load)
    # Use section_anchors from layout_writer to position images per-section.
    # Business sheet detail tables (Japanese labels, no cover/revision detail).
    for sheet_name, added in append_business_detail_tables(ctx, document).items():
        report.added_rows[sheet_name] = report.added_rows.get(sheet_name, 0) + added

    if screen_dir is not None:
        ws_layout = ctx.wb["画面レイアウト"]
        embedded = embed_layout_screenshots(
            ws_layout, screen_dir,
            section_anchors=section_anchors,
        )
        report.warnings.append(
            f"Screenshot embedder: re-injected {embedded} images from {screen_dir.name}"
        )

    # Save atomically — write to .tmp then rename
    tmp_path = output_path.with_suffix(".xlsx.tmp")
    tmp_path.parent.mkdir(parents=True, exist_ok=True)
    ctx.wb.save(tmp_path)
    tmp_path.replace(output_path)

    for sheet_name, added in ctx.added_rows.items():
        report.added_rows[sheet_name] = report.added_rows.get(sheet_name, 0) + added
    return report
