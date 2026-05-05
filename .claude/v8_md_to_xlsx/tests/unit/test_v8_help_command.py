from __future__ import annotations

from pathlib import Path

import pytest

from tools.command_surface import format_command_report


@pytest.mark.unit
def test_help_command_report_lists_all_v1_commands() -> None:
    command_lines = [
        "- /v8-xlsx:help — Show the v1 command surface.",
        "- /v8-xlsx:convert <md> --out <xlsx> — Convert markdown to XLSX.",
        "- /v8-xlsx:rri <md> --out <xlsx> — Run the iterative repair pipeline.",
        "- /v8-xlsx:audit <xlsx> — Audit a generated workbook.",
        "- /v8-xlsx:snapshot <xlsx> — Render HTML snapshots from a workbook.",
    ]

    report = format_command_report(
        status="ready",
        artifacts=[],
        summary=command_lines,
        next_action="Choose one /v8-xlsx:* command to run next.",
    )

    assert report.count("/v8-xlsx:") >= 5
    assert "snapshot <xlsx>" in report
    assert "audit a generated workbook" in report.lower()


@pytest.mark.unit
def test_help_command_report_keeps_scope_boundaries_visible() -> None:
    report = format_command_report(
        status="ready",
        artifacts=[],
        summary=[
            "- /v8-xlsx:convert <md> --out <xlsx> — Convert markdown to XLSX.",
            "- /v8-xlsx:snapshot <xlsx> — Separate from convert in v1.",
            "- /v8-xlsx:audit <xlsx> — Focuses on generated XLSX outputs in v1.",
        ],
        next_action="Run /v8-xlsx:help for discovery or choose a command.",
    )

    assert "Separate from convert in v1" in report
    assert "Focuses on generated XLSX outputs in v1" in report
    assert "reviewer" not in report.lower()
    assert "provider" not in report.lower()


@pytest.mark.unit
def test_help_command_markdown_uses_shared_report_shape() -> None:
    help_file = Path("D:/scripts/v8_md_to_xlsx/.claude/commands/v8-xlsx/help.md")
    content = help_file.read_text(encoding="utf-8")

    assert "Status:" in content
    assert "Artifacts:" in content
    assert "Summary:" in content
    assert "Next action:" in content
