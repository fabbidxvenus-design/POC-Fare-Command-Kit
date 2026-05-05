from __future__ import annotations

from pathlib import Path

import pytest


COMMAND_FILES = {
    "help": Path("D:/scripts/v8_md_to_xlsx/.claude/commands/v8-xlsx/help.md"),
    "convert": Path("D:/scripts/v8_md_to_xlsx/.claude/commands/v8-xlsx/convert.md"),
    "rri": Path("D:/scripts/v8_md_to_xlsx/.claude/commands/v8-xlsx/rri.md"),
    "audit": Path("D:/scripts/v8_md_to_xlsx/.claude/commands/v8-xlsx/audit.md"),
    "snapshot": Path("D:/scripts/v8_md_to_xlsx/.claude/commands/v8-xlsx/snapshot.md"),
}


@pytest.mark.unit
@pytest.mark.parametrize("command_name", list(COMMAND_FILES))
def test_command_surface_reports_use_shared_sections(command_name: str) -> None:
    command_file = COMMAND_FILES[command_name]
    content = command_file.read_text(encoding="utf-8")

    assert "Status:" in content
    assert "Artifacts:" in content
    assert "Summary:" in content
    assert "Next action:" in content


@pytest.mark.unit
def test_command_surface_lists_expected_v1_commands() -> None:
    help_content = COMMAND_FILES["help"].read_text(encoding="utf-8")

    assert "/v8-xlsx:convert <md> --out <xlsx>" in help_content
    assert "/v8-xlsx:rri <md> --out <xlsx>" in help_content
    assert "/v8-xlsx:audit <xlsx>" in help_content
    assert "/v8-xlsx:snapshot <xlsx>" in help_content


@pytest.mark.unit
def test_command_surface_reports_artifact_paths_or_artifact_expectations() -> None:
    command_expectations = {
        "convert": "output workbook path",
        "rri": "output workbook path",
        "audit": "audited workbook path",
        "snapshot": "generated html snapshot path",
    }

    for command_name, artifact_text in command_expectations.items():
        content = COMMAND_FILES[command_name].read_text(encoding="utf-8").lower()
        assert artifact_text in content


@pytest.mark.unit
def test_command_surface_preserves_v1_scope_boundaries() -> None:
    convert_content = COMMAND_FILES["convert"].read_text(encoding="utf-8").lower()
    rri_content = COMMAND_FILES["rri"].read_text(encoding="utf-8").lower()
    audit_content = COMMAND_FILES["audit"].read_text(encoding="utf-8").lower()
    snapshot_content = COMMAND_FILES["snapshot"].read_text(encoding="utf-8").lower()

    assert "snapshot generation stays in /v8-xlsx:snapshot" in convert_content
    assert "retry handling stays inside the existing iterative repair pipeline" in rri_content
    assert "focuses on generated xlsx outputs in v1" in audit_content
    assert "accepts existing .xlsx workbook input only in v1" in snapshot_content
