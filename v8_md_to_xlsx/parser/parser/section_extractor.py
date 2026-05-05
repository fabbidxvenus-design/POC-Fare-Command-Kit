"""Section extractor — find ranges of lines under ## / ### / #### headers.

Ported from v5 MDParser._find_section_range with cleaner type hints and support
for multiple header levels.
"""
from __future__ import annotations


def find_section_range(
    lines: list[str],
    section_header: str,
    min_level: int = 2,
    max_level: int = 3,
) -> tuple[int, int]:
    """Locate a section by fuzzy header text match.

    Args:
        lines: file as list of lines (no trailing newlines)
        section_header: substring to match in the header line
            (e.g., "画面項目一覧", "表示項目", "振る舞い定義")
        min_level: minimum header depth (2 = "## ", 3 = "### ", 4 = "#### ")
        max_level: maximum header depth to consider as an "end" marker

    Returns:
        (start_idx, end_idx) — start is the line AFTER the header; end is the
        next header line at `max_level` or shallower, or len(lines).
    """
    start = None
    start_level = None
    for i, line in enumerate(lines):
        stripped = line.lstrip()
        # Header depth = leading #
        hashes = len(line) - len(line.lstrip("#"))
        if hashes == 0 or not stripped.startswith("#"):
            # Actually, counting differently: strip leading # chars
            hashes = 0
            for c in line:
                if c == "#":
                    hashes += 1
                else:
                    break
        if start is None:
            if min_level <= hashes <= max_level + 2 and section_header in line:
                start = i + 1
                start_level = hashes
        else:
            # End at next header of level <= start_level
            if 1 <= hashes <= (start_level or max_level):
                return (start, i)
    if start is not None:
        return (start, len(lines))
    return (0, 0)


def find_subsections(
    lines: list[str],
    section_header: str,
    subsection_level: int = 4,
) -> dict[str, tuple[int, int]]:
    """Find all `#### ...` subsections within a parent `## ...` or `### ...` block.

    Returns dict: {subsection_title: (start_idx, end_idx)}.
    """
    parent_s, parent_e = find_section_range(lines, section_header)
    if parent_s == parent_e == 0:
        return {}

    result: dict[str, tuple[int, int]] = {}
    prefix = "#" * subsection_level + " "
    current_title = None
    current_start = None
    for i in range(parent_s, parent_e):
        line = lines[i]
        if line.startswith(prefix):
            if current_title is not None and current_start is not None:
                result[current_title] = (current_start, i)
            current_title = line[len(prefix):].strip()
            current_start = i + 1
        elif line.lstrip().startswith("#") and not line.startswith("#" * (subsection_level + 1)):
            # Higher-level header breaks subsection flow
            if current_title is not None and current_start is not None:
                result[current_title] = (current_start, i)
                current_title = None
                current_start = None
    if current_title is not None and current_start is not None:
        result[current_title] = (current_start, parent_e)
    return result
