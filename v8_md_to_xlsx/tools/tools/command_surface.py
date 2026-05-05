from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
COMMAND_DIRECTORY = PROJECT_ROOT / ".claude" / "commands" / "v8-xlsx"


def get_command_directory() -> Path:
    return COMMAND_DIRECTORY


def format_command_report(
    *,
    status: str,
    artifacts: list[str],
    summary: list[str],
    next_action: str,
) -> str:
    artifact_lines = artifacts or ["none"]

    lines = [f"Status: {status}", "", "Artifacts:"]
    lines.extend(f"- {artifact}" for artifact in artifact_lines)
    lines.append("")
    lines.append("Summary:")
    lines.extend(f"- {item}" for item in summary)
    lines.append("")
    lines.append(f"Next action: {next_action}")
    return "\n".join(lines)
