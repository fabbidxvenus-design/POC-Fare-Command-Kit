"""Text normalizers — BOM strip, line endings, full-width ASCII."""
from __future__ import annotations

# Full-width digit/letter to half-width translation table
# Only ASCII-range (0-9, A-Z, a-z) — preserves 漢数字 (一, 二, 三) which are NOT
# full-width ASCII.
_FW_TO_HW = {
    **{chr(0xFF10 + i): str(i) for i in range(10)},        # ０-９ → 0-9
    **{chr(0xFF21 + i): chr(ord("A") + i) for i in range(26)},  # Ａ-Ｚ → A-Z
    **{chr(0xFF41 + i): chr(ord("a") + i) for i in range(26)},  # ａ-ｚ → a-z
}
_TRANS = str.maketrans(_FW_TO_HW)


def strip_bom(text: str) -> str:
    """Remove UTF-8 BOM if present."""
    return text.lstrip("\ufeff")


def normalize_line_endings(text: str) -> str:
    """Convert CRLF/CR to LF."""
    return text.replace("\r\n", "\n").replace("\r", "\n")


def zenkaku_to_hankaku_ascii(text: str) -> str:
    """Convert full-width ASCII chars (０-９, Ａ-Ｚ, ａ-ｚ) to half-width.

    Leaves 漢数字 (一, 二, 三) and other non-ASCII full-width characters alone.
    """
    return text.translate(_TRANS)


def normalize_text(text: str) -> str:
    """Apply all normalizers in standard order."""
    return zenkaku_to_hankaku_ascii(normalize_line_endings(strip_bom(text)))
