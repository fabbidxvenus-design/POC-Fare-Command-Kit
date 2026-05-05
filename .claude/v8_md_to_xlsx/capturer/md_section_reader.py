"""MDSectionReader — reads MD design spec and builds SectionCapturePlan list.

Extracts sections from ### 1.4 表示項目 subsections.
Always produces S0 (overview) as the first element, followed by S1..SN.
"""
from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path
from typing import List

# Add parent dir to sys.path so parser imports work when called from capturer/
_HERE = Path(__file__).parent.parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from parser.normalizers import normalize_text
from parser.section_extractor import find_subsections
from parser.table_parser import parse_md_tables

from .models import SectionCapturePlan

# ---------------------------------------------------------------------------
# Keyword → CSS selector mapping
# ---------------------------------------------------------------------------
_SELECTOR_MAP: list[tuple[list[str], str]] = [
    (["5タブ"], "__TABBED_FORM__"),
    (["送り状一覧"], "__DATAGRID_INDEX__:0:.MuiDataGrid-root"),
    (["配車実績"], "__DATAGRID_INDEX__:1:.MuiDataGrid-root"),
    (["送り状項目", "Invoice Record Section"], ".MuiDataGrid-root"),
    (["検索"], ".ant-collapse"),
    (["一覧", "グリッド", "サマリ"], ".MuiDataGrid-root"),
    (["編集フォーム", "編集エリア"], "form.ant-form"),
    (["入力フォーム", "入力エリア", "入力項目"], "form.ant-form"),
    (["配車"], ".MuiDataGrid-root"),
]

# ---------------------------------------------------------------------------
# Section type classification
# ---------------------------------------------------------------------------
def _classify_section(name: str) -> str:
    """Classify a section name into a type."""
    if any(k in name for k in ["検索条件", "検索エリア", "検索パネル"]):
        return "search"
    if any(k in name for k in ["一覧", "グリッド", "データグリッド", "サマリ"]):
        return "grid"
    if any(k in name for k in ["編集フォーム", "編集エリア", "入力フォーム", "入力エリア", "入力項目"]):
        return "form"
    if any(k in name for k in ["配車"]) and any(k in name for k in ["一覧", "グリッド"]):
        return "grid"
    return "other"


class MDSectionReader:
    """Read an MD design spec file and produce a list of SectionCapturePlan."""

    def read(self, md_path: Path) -> List[SectionCapturePlan]:
        """Parse MD file and return capture plans.

        Always returns S0 (overview) as plans[0], followed by one plan per
        #### subsection found under ### 1.4 表示項目.
        """
        md_path = Path(md_path)
        if not md_path.exists():
            raise FileNotFoundError(md_path)

        raw = md_path.read_text(encoding="utf-8-sig")
        text = normalize_text(raw)
        lines = text.split("\n")

        screen_name = self._extract_screen_name(md_path, lines)

        # S0 — overview (always first)
        plans: List[SectionCapturePlan] = [
            SectionCapturePlan(
                index=0,
                name="overview",
                slug=self._slugify(0, "overview"),
                items=[],
                scroll_selector=None,
                excel_order=0,
                section_text=None,  # No text matching for overview
            )
        ]

        # S1..SN — one per #### subsection under ### 1.4 表示項目
        subsections = find_subsections(lines, "表示項目", subsection_level=4)
        for n, (title, (s, e)) in enumerate(subsections.items(), start=1):
            items = self._extract_items(lines[s:e])
            selector = self._build_scroll_selector(title)
            slug = self._slugify(n, title)
            section_text = self._extract_section_text(title)
            plans.append(
                SectionCapturePlan(
                    index=n,
                    name=title,
                    slug=slug,
                    items=items,
                    scroll_selector=selector,
                    excel_order=n,
                    section_text=section_text,
                )
            )

        return plans

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _extract_section_text(self, heading: str) -> str:
        """Extract clean section name from MD heading.
        
        Examples:
            "1.4.1 検索条件エリア" → "検索条件エリア"
            "1.4.2 一覧" → "一覧"
            "検索条件エリア" → "検索条件エリア" (no numbering)
        """
        # Remove leading numbering pattern (e.g., "1.4.1 ", "1.4.2 ")
        # Pattern: one or more digits followed by dots and spaces
        cleaned = re.sub(r"^[\d.]+\s+", "", heading)
        return cleaned.strip()

    def _extract_screen_name(self, md_path: Path, lines: list[str]) -> str:
        """Get screen name from metadata (screen_name_physical) or filename."""
        # Look for 画面物理名 or screen_name_physical in the first 60 lines
        for line in lines[:60]:
            if "画面物理名" in line or "screen_name_physical" in line:
                m = re.search(r"[:|：]\s*\*?\*?([A-Za-z][A-Za-z0-9]+)\*?\*?", line)
                if m:
                    return m.group(1)
            # Also match **画面ID**: JMst0600 style — but we want the physical name
            # so skip 画面ID lines unless they contain a Latin identifier
        # Fallback: filename prefix before first '-'
        stem = md_path.stem
        if "-" in stem:
            return stem.split("-")[0]
        return stem

    def _build_scroll_selector(self, section_name: str) -> str | None:
        """Map section name to CSS selector via keyword matching."""
        for keywords, selector in _SELECTOR_MAP:
            for kw in keywords:
                if kw in section_name:
                    return selector
        return None

    def _slugify(self, index: int, name: str) -> str:
        """Convert section name to a valid filename slug: s{n}-[a-z0-9-]+."""
        # Normalize unicode (NFKD) then encode to ASCII, dropping non-ASCII
        normalized = unicodedata.normalize("NFKD", name)
        ascii_str = normalized.encode("ascii", "ignore").decode("ascii")
        # Lowercase, replace spaces/underscores with hyphens
        slug_part = ascii_str.lower()
        slug_part = re.sub(r"[\s_]+", "-", slug_part)
        # Remove anything that isn't alphanumeric or hyphen
        slug_part = re.sub(r"[^a-z0-9-]", "", slug_part)
        # Collapse multiple hyphens and strip leading/trailing hyphens
        slug_part = re.sub(r"-{2,}", "-", slug_part).strip("-")
        # Fallback if nothing remains
        if not slug_part:
            slug_part = "section"
        return f"s{index}-{slug_part}"

    def _extract_items(self, section_lines: list[str]) -> list[str]:
        """Extract item names from the first markdown table in section_lines."""
        tables = parse_md_tables(section_lines)
        if not tables:
            return []
        first_table = tables[0]
        items: list[str] = []
        for row in first_table:
            name = row.get("項目名", "").strip()
            if not name:
                name = next(iter(row.values()), "").strip()
            if name:
                items.append(name)
        return items

    def infer_setup_flow(self, plans: List[SectionCapturePlan]) -> list[dict]:
        """Auto-generate setup steps from section types in the capture plans.

        Rules derived from MD section patterns:
        - Has "grid" section → need to search first
        - Has "search" section with required field (区分) → need to select before search
        - Has "form" section → need to click first grid row after search
        - Only "form/input" sections → no setup needed
        """
        section_plans = [p for p in plans if p.index > 0]
        types = [_classify_section(p.name) for p in section_plans]

        has_search = "search" in types
        has_grid = "grid" in types
        has_form = "form" in types
        needs_kubun = any(
            "区分" in (p.items[0] if p.items else "") or "区分" in p.name
            for p in section_plans
            if _classify_section(p.name) == "search"
        )

        steps: list[dict] = []

        if not has_grid and not has_search:
            # Pure input form — no setup needed
            return steps

        # Wait for page to settle
        steps.append({"action": "wait", "ms": 500})

        # If search has 区分 as first required field, select it
        if has_search and needs_kubun:
            steps.append({
                "action": "select_option",
                "selector": ".ant-collapse-panel .ant-select",
                "value": "業者",
                "description": "区分 = 業者 を選択 (auto-inferred)",
            })
            steps.append({"action": "wait", "ms": 300})

        # Click search button if there's a grid to populate
        if has_grid:
            steps.append({
                "action": "click_button",
                "text": "検索",
                "description": "検索ボタンをクリック (auto-inferred)",
            })
            steps.append({"action": "wait", "ms": 2000, "description": "検索結果を待つ"})

        # Click first row if there's an edit form
        if has_form and has_grid:
            steps.append({
                "action": "click_first_row",
                "selector": ".MuiDataGrid-row",
                "description": "最初の行をクリック → フォームを表示 (auto-inferred)",
            })
            steps.append({"action": "wait", "ms": 600})

        return steps
