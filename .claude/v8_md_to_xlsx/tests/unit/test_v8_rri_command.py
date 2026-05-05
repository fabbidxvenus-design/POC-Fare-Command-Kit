from __future__ import annotations

from pathlib import Path

import pytest


@pytest.mark.unit
def test_rri_command_markdown_requires_explicit_out_flag() -> None:
    rri_file = Path("D:/scripts/v8_md_to_xlsx/.claude/commands/v8-xlsx/rri.md")
    content = rri_file.read_text(encoding="utf-8")

    assert "/v8-xlsx:rri <md> --out <xlsx>" in content
    assert "explicit output path" in content.lower()


@pytest.mark.unit
def test_rri_command_markdown_uses_shared_report_shape() -> None:
    rri_file = Path("D:/scripts/v8_md_to_xlsx/.claude/commands/v8-xlsx/rri.md")
    content = rri_file.read_text(encoding="utf-8")

    assert "Status:" in content
    assert "Artifacts:" in content
    assert "Summary:" in content
    assert "Next action:" in content


@pytest.mark.unit
def test_rri_command_markdown_keeps_v1_scope_boundaries() -> None:
    rri_file = Path("D:/scripts/v8_md_to_xlsx/.claude/commands/v8-xlsx/rri.md")
    content = rri_file.read_text(encoding="utf-8").lower()

    assert "existing iterative repair pipeline" in content
    assert "reviewer" not in content
    assert "provider" not in content
