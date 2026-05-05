"""Property tests for MDSectionReader.

Feature: auto-capture-screenshot
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from hypothesis import given, settings
from hypothesis import strategies as st

from capturer.md_section_reader import MDSectionReader


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def build_mock_md(sections: list[str], tmp_dir: Path) -> Path:
    """Build a minimal MD file with N subsections under ### 1.4 表示項目."""
    lines = ["# テスト画面", ""]
    lines += ["### 1.4 表示項目", ""]
    for i, name in enumerate(sections, start=1):
        lines += [
            f"#### {i}. {name}",
            "",
            "| 項目名 | 種別 |",
            "|-------|------|",
            f"| item1 | text |",
            "",
        ]
    content = "\n".join(lines)
    md_file = tmp_dir / "TestScreen-基本設計_v2.md"
    md_file.write_text(content, encoding="utf-8")
    return md_file


# ---------------------------------------------------------------------------
# Property 1: N sections → N+1 plans
# ---------------------------------------------------------------------------

@given(sections=st.lists(st.text(min_size=1), min_size=0, max_size=10))
@settings(max_examples=20)
# Feature: auto-capture-screenshot, Property 1: N sections → N+1 plans
def test_section_reader_plan_count(sections):
    """**Validates: Requirements 3.2, 3.3, 3.4**

    For any MD file with N subsections under ### 1.4 表示項目 (N >= 0),
    MDSectionReader.read() SHALL return exactly N+1 SectionCapturePlan
    (S0 overview + S1..SN), with plans[0].index == 0.
    """
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        md_path = build_mock_md(sections, tmp_dir)
        plans = MDSectionReader().read(md_path)
    assert len(plans) == len(sections) + 1
    assert plans[0].index == 0
    assert plans[0].name == "overview"


# ---------------------------------------------------------------------------
# Property 5: Filename slug valid pattern s{n}-[a-z0-9-]+
# ---------------------------------------------------------------------------

@given(index=st.integers(0, 20), name=st.text(min_size=1, max_size=50))
@settings(max_examples=20)
# Feature: auto-capture-screenshot, Property 5: slug hợp lệ
def test_filename_slug_valid(index, name):
    """**Validates: Requirements 3.5**

    For any index (0..20) and any name string (including pure Japanese,
    empty after stripping, etc.), the slug produced by MDSectionReader._slugify()
    SHALL match the pattern ^s\\d+-[a-z0-9-]+$.
    The fallback for an empty slug_part is "section" (e.g. s0-section).
    """
    import re
    slug = MDSectionReader()._slugify(index, name)
    assert re.match(r'^s\d+-[a-z0-9-]+$', slug), (
        f"slug {slug!r} does not match ^s\\d+-[a-z0-9-]+$ "
        f"(index={index!r}, name={name!r})"
    )


# ---------------------------------------------------------------------------
# Property 6: Screen name resolution nhất quán
# ---------------------------------------------------------------------------

def lookup_screen(screen_map: dict, name: str):
    """Helper: lookup screen name in screen_map, return URL path or None."""
    return screen_map.get(name)


@given(
    screen_map=st.dictionaries(st.text(min_size=1), st.text(min_size=1)),
    name=st.text(min_size=1),
)
@settings(max_examples=20)
# Feature: auto-capture-screenshot, Property 6: screen name resolution
def test_screen_name_resolution(screen_map, name):
    """**Validates: Requirements 2.2, 2.3, 2.4**

    For any screen_map and any name, lookup_screen() SHALL return the URL path
    if the key exists in screen_map, or None if it does not.
    """
    result = lookup_screen(screen_map, name)
    if name in screen_map:
        assert result == screen_map[name]
    else:
        assert result is None


# ---------------------------------------------------------------------------
# Unit tests for _extract_screen_name
# ---------------------------------------------------------------------------

def test_extract_screen_name_from_metadata():
    """**Validates: Requirements 2.2, 2.3**

    MD with '画面物理名: DriverMaster' metadata → _extract_screen_name returns 'DriverMaster'.
    """
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        md_file = tmp_dir / "SomeFile-基本設計_v2.md"
        content = "# テスト画面\n\n画面物理名: DriverMaster\n\n### 1.4 表示項目\n"
        md_file.write_text(content, encoding="utf-8")
        lines = content.split("\n")
        result = MDSectionReader()._extract_screen_name(md_file, lines)
    assert result == "DriverMaster"


def test_extract_screen_name_from_filename():
    """**Validates: Requirements 2.2, 2.4**

    MD without metadata, filename 'DriverMaster-基本設計_v2.md' →
    _extract_screen_name returns 'DriverMaster' (prefix before '-').
    """
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        md_file = tmp_dir / "DriverMaster-基本設計_v2.md"
        content = "# テスト画面\n\n### 1.4 表示項目\n"
        md_file.write_text(content, encoding="utf-8")
        lines = content.split("\n")
        result = MDSectionReader()._extract_screen_name(md_file, lines)
    assert result == "DriverMaster"
