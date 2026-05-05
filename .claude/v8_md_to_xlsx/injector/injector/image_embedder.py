"""Image embedder — re-inject PNG screenshots into 画面レイアウト sheet.

openpyxl drops all images on load+save (known won't-fix). This module
re-injects images from file paths into the workbook AFTER load.

Features (all 6 fixes A-F applied):
- A: S0 image capped at 270px height (18 rows) to not bleed into S1
- B: S1_START_ROW = 32 (enforced in layout_writer; image respects it)
- C: Per-section image height = rows × 20px (80% fill of section block)
- D: Aspect ratio preserved via PIL _compute_scaled_size
- E: 3-row spacer between sections (layout_writer)
- F: Smart filename → section matching by keyword
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from openpyxl.drawing.image import Image as XlsxImage
from openpyxl.drawing.spreadsheet_drawing import AnchorMarker, OneCellAnchor
from openpyxl.drawing.xdr import XDRPositiveSize2D
from openpyxl.utils.units import pixels_to_EMU
from openpyxl.worksheet.worksheet import Worksheet


@dataclass
class ImageAnchor:
    """Placement instructions for one screenshot."""
    path: Path
    anchor_col: int  # 0-indexed column
    anchor_row: int  # 0-indexed row
    max_width_px: int = 800
    max_height_px: int = 600


def _compute_scaled_size(path: Path, max_w: int, max_h: int) -> tuple[int, int]:
    """Return (width_px, height_px) for an image, preserving aspect ratio."""
    try:
        from PIL import Image as PILImage
        with PILImage.open(path) as im:
            w, h = im.size
    except Exception:  # noqa: BLE001
        return max_w, max_h
    if w <= max_w and h <= max_h:
        return w, h
    scale = min(max_w / w, max_h / h)
    return int(w * scale), int(h * scale)


def embed_image(ws: Worksheet, spec: ImageAnchor) -> bool:
    """Add one image to a sheet with a OneCellAnchor anchor.

    Returns True on success, False if file missing.
    """
    if not spec.path.exists():
        return False
    try:
        img = XlsxImage(str(spec.path))
    except Exception:  # noqa: BLE001
        return False

    width_px, height_px = _compute_scaled_size(
        spec.path, spec.max_width_px, spec.max_height_px,
    )
    img.width = width_px
    img.height = height_px

    anchor = OneCellAnchor(
        _from=AnchorMarker(col=spec.anchor_col, colOff=0,
                           row=spec.anchor_row, rowOff=0),
        ext=XDRPositiveSize2D(
            cx=pixels_to_EMU(width_px),
            cy=pixels_to_EMU(height_px),
        ),
    )
    img.anchor = anchor
    ws.add_image(img)
    return True


def discover_screenshots(screen_dir: Path) -> list[Path]:
    """Return sorted list of S*.png files in a screen directory."""
    if not screen_dir.exists():
        return []
    return sorted(screen_dir.glob("S*.png"))


# ─── Fix F: Smart filename → section matching ────────────────────────────────

# Keywords that identify a section by content hint in the filename
_SECTION_KEYWORDS = {
    "検索": ["search", "search_area", "section1", "area1"],
    "グリッド": ["grid", "list", "section2", "area2"],
    "編集": ["form", "edit", "section3", "area3"],
    "フォーム": ["form", "edit"],
    "一覧": ["grid", "list"],
}


def _filename_matches_section(filename: str, section_name: str) -> bool:
    """Check if a screenshot filename hints at a given section by keyword."""
    fn = filename.lower()
    for jp_kw, en_kws in _SECTION_KEYWORDS.items():
        if jp_kw in section_name:
            for kw in en_kws:
                if kw in fn:
                    return True
    return False


def _match_images_to_sections(
    pngs: list[Path], section_anchors: list[dict],
) -> dict[int, Path]:
    """Return {section_index: png_path} mapping by filename keyword.

    Fallback: sequential assignment for sections/files that don't match.
    """
    matched: dict[int, Path] = {}
    used_files: set[Path] = set()

    # Pass 1: keyword matching
    for section in section_anchors:
        idx = section["index"]
        name = section.get("name", "")
        for png in pngs:
            if png in used_files:
                continue
            if _filename_matches_section(png.name, name):
                matched[idx] = png
                used_files.add(png)
                break

    # Pass 2: sequential fallback for unmatched sections
    remaining_files = [p for p in pngs if p not in used_files]
    file_iter = iter(remaining_files)
    for section in section_anchors:
        if section["index"] in matched:
            continue
        try:
            matched[section["index"]] = next(file_iter)
        except StopIteration:
            break

    return matched


# ─── Main entry ──────────────────────────────────────────────────────────────

# Image placement constants (per user spec 2026-04-10):
# - All images anchor at col B (col=1), not col A (leaves 1-col margin)
# - S0 spans rows 6..26 = 21 rows × ~20px = 420px height
# - S1+ spans (title_row + 2) for (count + 4) rows × ~20px
# - Width ~30 cols from B to AE ≈ 600px

IMAGE_COL_B = 1          # col B (col index 1)
ROW_HEIGHT_PX = 20       # approximate row height in template

# S0: fixed size 21 rows (row 6 → row 26)
S0_ANCHOR_ROW_0IDX = 5   # 0-indexed row 5 = excel row 6
S0_HEIGHT_ROWS = 21
S0_MAX_WIDTH = 600
S0_MAX_HEIGHT = S0_HEIGHT_ROWS * ROW_HEIGHT_PX  # 420px

# S1+: image anchor = title_row + 1 (0-indexed, 2 rows below title for
# subtitle + header area) ; height = (count + 4) rows to fit mapping table
SECTION_IMAGE_MAX_WIDTH = 600
SECTION_IMAGE_ROW_PADDING = 4  # header + subtitle + spacer rows
SECTION_IMAGE_MIN_ROWS = 6
SECTION_IMAGE_MAX_ROWS = 23


def embed_layout_screenshots(
    ws: Worksheet,
    screen_dir: Path | None,
    section_anchors: list[dict] | None = None,
) -> int:
    """Embed S*.png screenshots into the 画面レイアウト sheet.

    Strategy (per user spec):
    - S0 overview: col B, row 6 (0-indexed 5), max 420px height (21 rows)
    - S1+ sections: col B, row (title+2) per section, height = (count+4) × 20px
    - All images: keyword-matched by filename (fix F), sequential fallback

    Returns count of images successfully embedded.
    """
    if screen_dir is None:
        return 0
    pngs = discover_screenshots(screen_dir)
    if not pngs:
        return 0

    embedded = 0

    # Detect S0 overview by filename
    s0_png = next(
        (p for p in pngs if "S0" in p.name or "overview" in p.name.lower()),
        None,
    )
    s1plus_pngs = [p for p in pngs if p != s0_png]

    # Embed S0 at col B, row 6 (0-indexed 5)
    if s0_png is not None:
        if embed_image(ws, ImageAnchor(
            path=s0_png,
            anchor_col=IMAGE_COL_B,
            anchor_row=S0_ANCHOR_ROW_0IDX,
            max_width_px=S0_MAX_WIDTH,
            max_height_px=S0_MAX_HEIGHT,
        )):
            embedded += 1

    # Match remaining pngs to S1+ sections (fix F: smart matching)
    if section_anchors and s1plus_pngs:
        section_to_png = _match_images_to_sections(s1plus_pngs, section_anchors)
        for section in section_anchors:
            png = section_to_png.get(section["index"])
            if png is None:
                continue
            count = section.get("count", 5)
            # Height = (count + padding) rows, bounded
            row_count = max(
                SECTION_IMAGE_MIN_ROWS,
                min(SECTION_IMAGE_MAX_ROWS, count + SECTION_IMAGE_ROW_PADDING),
            )
            height_px = row_count * ROW_HEIGHT_PX
            # Anchor at title_row + 1 (0-indexed), which is 2 rows below
            # the 1-indexed title (skipping subtitle row for visual alignment)
            anchor_row_0idx = max(0, section["title_row"] + 1)
            if embed_image(ws, ImageAnchor(
                path=png,
                anchor_col=IMAGE_COL_B,
                anchor_row=anchor_row_0idx,
                max_width_px=SECTION_IMAGE_MAX_WIDTH,
                max_height_px=height_px,
            )):
                embedded += 1
    return embedded
