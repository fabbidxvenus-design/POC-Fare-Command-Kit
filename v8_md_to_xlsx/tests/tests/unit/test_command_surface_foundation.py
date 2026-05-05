from __future__ import annotations

from pathlib import Path

import pytest

from tools.command_surface import format_command_report, get_command_directory


@pytest.mark.unit
def test_format_command_report_includes_required_sections(tmp_path: Path) -> None:
    output_path = tmp_path / "out.xlsx"

    report = format_command_report(
        status="ready",
        artifacts=[str(output_path)],
        summary=["Foundation scaffold is in place."],
        next_action="Implement /v8-xlsx:help.",
    )

    assert "Status:" in report
    assert "Artifacts:" in report
    assert "Summary:" in report
    assert "Next action:" in report
    assert str(output_path) in report


@pytest.mark.unit
def test_format_command_report_handles_empty_artifacts() -> None:
    report = format_command_report(
        status="info",
        artifacts=[],
        summary=["No artifacts are produced for the foundation scaffold."],
        next_action="Add command files.",
    )

    assert "- none" in report


@pytest.mark.unit
def test_get_command_directory_points_to_v8_xlsx_namespace() -> None:
    command_dir = get_command_directory()

    assert command_dir.name == "v8-xlsx"
    assert command_dir.parent.name == "commands"
    assert command_dir.parent.parent.name == ".claude"
