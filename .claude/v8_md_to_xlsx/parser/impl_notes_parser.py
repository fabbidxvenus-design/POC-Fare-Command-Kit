"""Implementation notes parser — extracts notes + OQ-xxx open questions."""
from __future__ import annotations

import re
from typing import Any

from .section_extractor import find_section_range

_OQ_PATTERN = re.compile(
    r"^-\s*\[[ xX]\]\s*(OQ-\d+)[:：]\s*(.+?)(?:\s*--\s*owner\s*[:：]\s*(.+))?$"
)


def parse_impl_notes(lines: list[str]) -> list[dict[str, Any]]:
    """Parse 実装ノート + 未解決事項 → list of note entries for models.ImplNotes.

    Each entry has: category, topic, content, owner?, status?
    """
    notes_start, notes_end = find_section_range(lines, "実装ノート")
    oq_start, oq_end = find_section_range(lines, "未解決事項")

    results: list[dict[str, Any]] = []

    # Regular notes: "- **Topic**: content"
    counter = 0
    if notes_start != notes_end:
        for line in lines[notes_start:notes_end]:
            m = re.match(r"^\s*-\s*\*\*([^*]+?)\*\*[:：]\s*(.*)$", line)
            if m:
                counter += 1
                results.append({
                    "no": counter,
                    "category": "その他",
                    "topic": m.group(1).strip(),
                    "content": m.group(2).strip() or "(内容未記載)",
                    "owner": None,
                    "status": None,
                })

    # Open questions: "- [ ] OQ-001: question — owner: name"
    if oq_start != oq_end:
        for line in lines[oq_start:oq_end]:
            m = _OQ_PATTERN.match(line.strip())
            if m:
                counter += 1
                results.append({
                    "no": counter,
                    "category": "リスク",
                    "topic": m.group(1),  # OQ-001
                    "content": m.group(2).strip(),
                    "owner": (m.group(3) or "").strip() or None,
                    "status": "調査中",
                })

    return results
