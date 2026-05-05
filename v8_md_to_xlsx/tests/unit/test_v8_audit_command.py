from __future__ import annotations

from pathlib import Path

import pytest


@pytest.mark.unit
def test_audit_command_markdown_accepts_xlsx_input() -> None:
    audit_file = Path("D:/scripts/v8_md_to_xlsx/.claude/commands/v8-xlsx/audit.md")
    content = audit_file.read_text(encoding="utf-8")

    assert "/v8-xlsx:audit <xlsx>" in content
    assert "generated workbook" in content.lower()


@pytest.mark.unit
def test_audit_command_markdown_uses_shared_report_shape() -> None:
    audit_file = Path("D:/scripts/v8_md_to_xlsx/.claude/commands/v8-xlsx/audit.md")
    content = audit_file.read_text(encoding="utf-8")

    assert "Status:" in content
    assert "Artifacts:" in content
    assert "Summary:" in content
    assert "Next action:" in content


@pytest.mark.unit
def test_audit_command_markdown_keeps_v1_scope_boundaries() -> None:
    audit_file = Path("D:/scripts/v8_md_to_xlsx/.claude/commands/v8-xlsx/audit.md")
    content = audit_file.read_text(encoding="utf-8").lower()

    assert "generated xlsx outputs" in content
    assert "markdown" not in content
    assert "provider" not in content
