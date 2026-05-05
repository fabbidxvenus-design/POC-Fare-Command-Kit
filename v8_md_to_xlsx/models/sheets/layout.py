"""Screen layout (画面レイアウト) model — complex multi-section sheet.

v5-style content: S0 overview with 5 labeled blocks (画面概要 / 主な機能 /
業務ルール / 画面構成 / 画面遷移) + S1+ sections with screenshots.
"""
from __future__ import annotations

from ..common import StrictBase


class LayoutSection(StrictBase):
    """A single section (S0 overview, S1+ cropped regions)."""
    id: str  # "S0", "S1", etc.
    name: str  # "画面全体レイアウト", "検索条件エリア", etc.
    overview_text: str | None = None
    screenshot_path: str | None = None  # relative to project root
    mapping_table: list[dict[str, str]] = []  # list of {項目名, 種別} dicts


class Layout(StrictBase):
    """Full layout sheet with S0 overview blocks + sections.

    Fields below are consumed by layout_writer to populate the 5 labeled
    blocks on the right side of S0. Each corresponds to a v7-style section.
    """
    # Legacy fields (kept for compatibility)
    overview_summary: dict[str, str] = {}
    sections: list[LayoutSection] = []

    # v5-style S0 block content
    purpose: str | None = None              # from 1.1 画面概要 → **目的**
    screen_type: str | None = None          # from 1.1 画面概要 → **画面種別**
    functions: list[str] = []               # from 1.5.1 機能一覧
    business_rules: list[str] = []          # from 1.9 業務ルール table
    screen_composition: list[str] = []      # from 1.4 表示項目 subsections
    screen_transitions: list[str] = []      # from 1.2 画面遷移 bullets
