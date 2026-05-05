"""Screen layout parser — extracts S0 overview blocks + section info from MD.

Populates Layout model fields: purpose, screen_type, functions,
business_rules, screen_composition, screen_transitions, sections.

Ported from v5's MDParser.get_bullet_list / get_screen_transition /
get_subsection_tables / get_tables logic.
"""
from __future__ import annotations

import re
from typing import Any

from .section_extractor import find_section_range, find_subsections
from .table_parser import parse_md_tables

_SCREENSHOT_PATTERN = re.compile(r"!\[([^]]*)]\(([^)]+)\)")


def extract_code_blocks(lines: list[str]) -> list[str]:
    """Return all content inside ``` ... ``` code fences as strings."""
    blocks: list[str] = []
    in_block = False
    current: list[str] = []
    for line in lines:
        if line.strip().startswith("```"):
            if in_block:
                blocks.append("\n".join(current))
                current = []
                in_block = False
            else:
                in_block = True
            continue
        if in_block:
            current.append(line)
    if in_block and current:
        blocks.append("\n".join(current))
    return blocks


def extract_screenshot_refs(text: str) -> list[tuple[str, str]]:
    """Return list of (alt_text, image_path) for every `![alt](path)` ref."""
    return _SCREENSHOT_PATTERN.findall(text)


def _extract_labeled_value(lines: list[str], label: str) -> str | None:
    """Scan for `- **{label}**: value` line and return trimmed value."""
    pattern = re.compile(rf"^\s*-\s+\*\*{re.escape(label)}\*\*\s*[::]\s*(.*)$")
    for line in lines:
        m = pattern.match(line)
        if m:
            return m.group(1).strip()
    return None


def parse_screen_overview(lines: list[str]) -> dict[str, str | None]:
    """Extract 画面概要 block → {purpose, screen_type}."""
    s, e = find_section_range(lines, "画面概要")
    if s == e == 0:
        return {"purpose": None, "screen_type": None}
    block = lines[s:e]
    return {
        "purpose": _extract_labeled_value(block, "目的"),
        "screen_type": _extract_labeled_value(block, "画面種別"),
    }


def parse_screen_transitions(lines: list[str]) -> list[str]:
    """Extract bullets from 1.2 画面遷移 section."""
    s, e = find_section_range(lines, "画面遷移")
    if s == e == 0:
        return []
    results: list[str] = []
    for line in lines[s:e]:
        stripped = line.strip()
        if stripped.startswith("- **"):
            m = re.match(r"-\s+\*\*([^*]+)\*\*\s*[::]?\s*(.*)", stripped)
            if m:
                label = m.group(1).strip()
                value = m.group(2).strip()
                results.append(f"{label}: {value}" if value else label)
        elif stripped.startswith("- ") and not stripped.startswith("- **"):
            text = stripped[2:].strip()
            if text and "→" in text:
                results.append(text)
    return results


def parse_function_list(lines: list[str]) -> list[str]:
    """Extract function names from 1.5.1 機能一覧 numbered list."""
    subs = find_subsections(lines, "機能概要", subsection_level=4)
    target = None
    for title, rng in subs.items():
        if "機能一覧" in title:
            target = rng
            break
    if target is None:
        return []
    s, e = target
    results: list[str] = []
    for line in lines[s:e]:
        m = re.match(r"^\d+\.\s+\*\*([^*]+)\*\*\s*[::]\s*(.*)$", line)
        if m:
            results.append(m.group(1).strip())
    return results


def parse_business_rules(lines: list[str]) -> list[str]:
    """Extract rule names from 業務ルール table (column: ルール)."""
    s, e = find_section_range(lines, "業務ルール")
    if s == e == 0:
        return []
    tables = parse_md_tables(lines[s:e])
    if not tables:
        return []
    first = tables[0]
    names: list[str] = []
    for row in first:
        rule = row.get("ルール", "").strip()
        if rule:
            names.append(rule)
    return names


def parse_screen_composition(lines: list[str]) -> list[str]:
    """Count items per 1.4 表示項目 subsection → '{section} ({N}項目)'."""
    subs = find_subsections(lines, "表示項目", subsection_level=4)
    results: list[str] = []
    for title, (s, e) in subs.items():
        clean = re.sub(r"^[\d.]+\s*", "", title)
        clean = re.sub(r"\s*\(.*\)", "", clean).strip()
        tables = parse_md_tables(lines[s:e])
        count = len(tables[0]) if tables else 0
        results.append(f"{clean}（{count}項目）" if count else clean)
    return results


def parse_layout_sections(lines: list[str]) -> list[dict[str, Any]]:
    """Parse 画面レイアウト subsections → list of LayoutSection dicts.

    Each subsection (#### S1: ..., #### S2: ...) becomes one entry with:
      - id, name, overview_text, screenshot_path, mapping_table
    mapping_table is populated from the first markdown table found in the
    subsection (columns: 項目名, 種別).
    """
    subsections = find_subsections(lines, "画面レイアウト", subsection_level=4)
    sections: list[dict[str, Any]] = []
    for idx, (title, (s, e)) in enumerate(subsections.items()):
        sub_lines = lines[s:e]
        sub_text = "\n".join(sub_lines)
        screenshots = extract_screenshot_refs(sub_text)

        # Try to parse a mapping table (項目名 | 種別) from the subsection
        mapping: list[dict[str, str]] = []
        tables = parse_md_tables(sub_lines)
        if tables:
            for row in tables[0]:
                name = row.get("項目名", row.get("名前", "")).strip()
                kind = row.get("種別", row.get("タイプ", row.get("type", ""))).strip()
                if name:
                    mapping.append({"項目名": name, "種別": kind})

        sections.append({
            "id": f"S{idx}",
            "name": title,
            "overview_text": sub_text[:500],
            "screenshot_path": screenshots[0][1] if screenshots else None,
            "mapping_table": mapping,
        })
    return sections


def parse_layout_section(lines: list[str]) -> dict[str, Any]:
    """Full layout parser — populates all Layout model fields.

    Returns a dict ready for Layout(**result) construction.
    """
    overview = parse_screen_overview(lines)
    legacy_summary: dict[str, str] = {}
    if overview["purpose"]:
        legacy_summary["画面概要"] = overview["purpose"]

    sections = parse_layout_sections(lines)

    return {
        "overview_summary": legacy_summary,
        "sections": sections,
        "purpose": overview["purpose"],
        "screen_type": overview["screen_type"],
        "functions": parse_function_list(lines),
        "business_rules": parse_business_rules(lines),
        "screen_composition": parse_screen_composition(lines),
        "screen_transitions": parse_screen_transitions(lines),
    }
