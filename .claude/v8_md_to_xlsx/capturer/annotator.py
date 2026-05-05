"""Annotator: draw bounding boxes and numbered circles on screenshots using Pillow."""

from __future__ import annotations

from pathlib import Path
from typing import List

from PIL import Image, ImageDraw, ImageFont

from .models import FieldBBox, SectionBBox

PALETTE = ["#E63946", "#2A9D8F", "#E9C46A", "#F4A261", "#457B9D", "#6A4C93"]
CIRCLE_DIAMETER = 24   # px
CIRCLE_COLOR = "#FF0000"
TEXT_COLOR = "#FFFFFF"
FONT_SIZE = 14
BORDER_WIDTH = 2
MAX_ITEMS = 999


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Try to load a TrueType font, fall back to default."""
    candidates = [
        "DejaVuSans-Bold.ttf",
        "DejaVuSans.ttf",
        "Arial.ttf",
        "arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "C:/Windows/Fonts/arial.ttf",
    ]
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size)
        except (OSError, IOError):
            continue
    return ImageFont.load_default()


class Annotator:
    """Draw annotations on images using Pillow."""

    def annotate_overview(
        self,
        img_path: Path,
        section_bboxes: List[SectionBBox],
    ) -> None:
        """Draw colored bounding boxes + labels on S0 overview image. In-place."""
        img = Image.open(img_path).convert("RGBA")
        draw = ImageDraw.Draw(img)

        for i, bbox in enumerate(section_bboxes):
            label = bbox.section_name
            self._draw_bbox(draw, bbox, label)

        img = img.convert("RGB")
        img.save(img_path)

    def annotate_section(
        self,
        img_path: Path,
        items: List[str],
        field_bboxes: List[FieldBBox] | None = None,
        section_bbox: dict | None = None,
    ) -> None:
        """Draw numbered circles on S1+ section image. In-place.

        Places circles at actual DOM field positions using field_bboxes.
        Each circle number matches the item_number from the MD spec (1-indexed).
        Only draws circles for fields that were successfully matched in the DOM.
        If no field_bboxes, draws nothing (avoids misleading positional fallback).
        """
        img = Image.open(img_path).convert("RGBA")
        draw = ImageDraw.Draw(img)

        if not field_bboxes:
            img.convert("RGB").save(img_path)
            return

        # Use actual DOM coordinates — convert from page-absolute to image-relative
        origin_x = section_bbox["x"] if section_bbox else 0
        origin_y = section_bbox["y"] if section_bbox else 0
        pad = 8  # must match screenshot_bbox padding in browser_driver

        for fb in field_bboxes:
            if fb.item_number > MAX_ITEMS:
                continue
            # Center of the field element, relative to the cropped image
            cx = (fb.x - origin_x + pad) + fb.width // 2
            cy = (fb.y - origin_y + pad) + fb.height // 2
            # Clamp to image bounds
            cx = max(12, min(img.width - 12, cx))
            cy = max(12, min(img.height - 12, cy))
            self._draw_circle_number(draw, cx, cy, fb.item_number)

        img = img.convert("RGB")
        img.save(img_path)

    def _draw_circle_number(
        self,
        draw: ImageDraw.ImageDraw,
        x: int,
        y: int,
        number: int,
    ) -> None:
        """Draw red circle with white number centered at (x, y)."""
        r = CIRCLE_DIAMETER // 2
        x0 = x - r
        y0 = y - r
        x1 = x + r
        y1 = y + r

        draw.ellipse([x0, y0, x1, y1], fill=CIRCLE_COLOR, outline=CIRCLE_COLOR)

        font = _load_font(FONT_SIZE)
        text = str(number)

        # Center text in circle
        try:
            bbox = draw.textbbox((0, 0), text, font=font)
            tw = bbox[2] - bbox[0]
            th = bbox[3] - bbox[1]
        except AttributeError:
            # Older Pillow fallback
            tw, th = draw.textsize(text, font=font)  # type: ignore[attr-defined]

        tx = x - tw // 2
        ty = y - th // 2
        draw.text((tx, ty), text, fill=TEXT_COLOR, font=font)

    def _draw_bbox(
        self,
        draw: ImageDraw.ImageDraw,
        bbox: SectionBBox,
        label: str,
    ) -> None:
        """Draw rectangle outline + label at top-left corner."""
        x0 = bbox.x
        y0 = bbox.y
        x1 = bbox.x + bbox.width
        y1 = bbox.y + bbox.height

        draw.rectangle([x0, y0, x1, y1], outline=bbox.color, width=BORDER_WIDTH)

        font = _load_font(FONT_SIZE)
        draw.text((x0 + 2, y0 + 2), label, fill=bbox.color, font=font)
