"""Behavior parser — parses `### 振る舞い定義` with Given/When/Then + 処理の流れ.

Port of v5 get_behavior_sections with cleaner structure + warnings.
"""
from __future__ import annotations

import re
from typing import Any

from .section_extractor import find_section_range


def parse_behaviors(lines: list[str]) -> list[dict[str, Any]]:
    """Return list of behavior dicts: {no, proc_name, scenario, client_flow, server_proc}."""
    start, end = find_section_range(lines, "振る舞い定義")
    if start == end == 0:
        return []

    results: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    counter = 0
    server_mode = False
    in_steps = False
    step_lines: list[str] = []
    server_lines: list[str] = []
    scenario_lines: list[str] = []

    def _flush():
        nonlocal current, step_lines, server_lines, scenario_lines
        if current is None:
            return
        current["client_flow"] = "\n".join(step_lines).strip() or "(未記載)"
        if server_lines:
            current["server_proc"] = "\n".join(server_lines).strip()
        if scenario_lines:
            current["scenario"] = "\n".join(scenario_lines).strip()
        results.append(current)
        step_lines = []
        server_lines = []
        scenario_lines = []

    for line in lines[start:end]:
        if line.startswith("#### "):
            _flush()
            counter += 1
            raw_name = line.lstrip("# ").strip()
            # Strip numbering like "1.7.1 "
            name = re.sub(r"^\d+(\.\d+)*\s*", "", raw_name)
            current = {
                "no": counter,
                "proc_name": name,
                "scenario": None,
                "client_flow": "",
                "server_proc": None,
                "remarks": None,
            }
            server_mode = False
            in_steps = False
        elif current is not None:
            if line.startswith("- **Given**") or line.startswith("- **When**") or line.startswith("- **Then**"):
                scenario_lines.append(line.lstrip("- ").strip())
            elif line.startswith("**サーバーサイド処理**"):
                server_mode = True
                in_steps = False
            elif line.startswith("**処理の流れ**"):
                in_steps = True
                server_mode = False
            elif re.match(r"^\d+\.\s+", line):
                step = re.sub(r"^\d+\.\s+", "", line).strip()
                if step:
                    if server_mode:
                        server_lines.append(step)
                    elif in_steps:
                        step_lines.append(step)

    _flush()
    return results
