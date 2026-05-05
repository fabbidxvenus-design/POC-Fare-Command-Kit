from __future__ import annotations

from pathlib import Path

import pytest


@pytest.mark.unit
def test_snapshot_command_markdown_accepts_xlsx_input() -> None:
    snapshot_file = Path("D:/scripts/v8_md_to_xlsx/.claude/commands/v8-xlsx/snapshot.md")
    content = snapshot_file.read_text(encoding="utf-8")

    assert "/v8-xlsx:snapshot <xlsx>" in content
    assert ".xlsx" in content.lower()


@pytest.mark.unit
def test_snapshot_command_markdown_uses_shared_report_shape() -> None:
    snapshot_file = Path("D:/scripts/v8_md_to_xlsx/.claude/commands/v8-xlsx/snapshot.md")
    content = snapshot_file.read_text(encoding="utf-8")

    assert "Status:" in content
    assert "Artifacts:" in content
    assert "Summary:" in content
    assert "Next action:" in content


@pytest.mark.unit
def test_snapshot_command_markdown_keeps_v1_scope_boundaries() -> None:
    snapshot_file = Path("D:/scripts/v8_md_to_xlsx/.claude/commands/v8-xlsx/snapshot.md")
    content = snapshot_file.read_text(encoding="utf-8").lower()

    assert "stays separate from convert" in content
    assert "markdown input" not in content
    assert "provider" not in content
