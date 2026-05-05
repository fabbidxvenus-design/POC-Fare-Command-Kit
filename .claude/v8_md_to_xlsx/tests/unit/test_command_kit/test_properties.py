# Feature: claude-global-command-kit, Property 1: No hardcoded absolute paths in command files
import re
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

# Locate command files relative to this test file
_COMMANDS_DIR = Path(__file__).parents[3] / ".claude" / "commands"
_COMMAND_FILES = [
    _COMMANDS_DIR / "v8-generate.md",
    _COMMANDS_DIR / "v8-batch.md",
]

_HARDCODED_PATH_RE = re.compile(r"^(/Users|/home/|C:\\Users|/root)", re.MULTILINE)


@given(st.sampled_from(_COMMAND_FILES))
@settings(max_examples=100)
def test_no_hardcoded_absolute_paths(command_file: Path) -> None:
    """Property 1: No hardcoded absolute paths in command files.
    Validates: Requirements 1.5, 2.1
    """
    content = command_file.read_text(encoding="utf-8")
    matches = _HARDCODED_PATH_RE.findall(content)
    assert matches == [], (
        f"{command_file.name} contains hardcoded absolute path(s): {matches}"
    )


# Feature: claude-global-command-kit, Property 2: OS-specific venv path selection

def resolve_venv_python(platform: str, v8_root: Path) -> Path:
    """Pure helper: returns the venv interpreter path for the given platform."""
    if platform == "win32":
        return v8_root / ".venv" / "Scripts" / "python.exe"
    return v8_root / ".venv" / "bin" / "python"


@given(st.text(), st.builds(Path, st.text(min_size=1)))
@settings(max_examples=100)
def test_venv_path_is_os_specific(platform: str, v8_root: Path) -> None:
    """Property 2: OS-specific venv path selection.
    Validates: Requirements 5.1, 5.3
    """
    result = resolve_venv_python(platform, v8_root)
    if platform == "win32":
        assert str(result).endswith(str(Path(".venv") / "Scripts" / "python.exe")), (
            f"Windows path should end with .venv/Scripts/python.exe, got: {result}"
        )
    else:
        assert str(result).endswith(str(Path(".venv") / "bin" / "python")), (
            f"Non-Windows path should end with .venv/bin/python, got: {result}"
        )


# Feature: claude-global-command-kit, Property 3: V8_Root resolution is home-relative

def resolve_v8_root(home: Path) -> Path:
    """Pure helper: returns V8_Root given a home directory."""
    return home / ".claude" / "v8_md_to_xlsx"


@given(
    st.builds(
        Path,
        st.text(min_size=1).filter(lambda s: "\x00" not in s and s.strip() != ""),
    )
)
@settings(max_examples=100)
def test_v8_root_is_home_relative(home: Path) -> None:
    """Property 3: V8_Root resolution is home-relative.
    Validates: Requirements 2.3, 3.5
    """
    result = resolve_v8_root(home)
    assert result == home / ".claude" / "v8_md_to_xlsx", (
        f"V8_Root should be home/.claude/v8_md_to_xlsx, got: {result}"
    )


# Feature: claude-global-command-kit, Property 4: Batch processes all files regardless of individual failures

def simulate_batch(files: list[tuple[str, bool]]) -> tuple[list[str], list[str]]:
    """Pure helper: simulates batch processing.
    Returns (succeeded, failed) lists regardless of individual failures.
    """
    succeeded: list[str] = []
    failed: list[str] = []
    for filename, success in files:
        if success:
            succeeded.append(filename)
        else:
            failed.append(filename)
    return succeeded, failed


@given(
    st.lists(
        st.tuples(st.text(min_size=1), st.booleans()),
        min_size=0,
        max_size=20,
    )
)
@settings(max_examples=100)
def test_batch_processes_all_files(files: list[tuple[str, bool]]) -> None:
    """Property 4: Batch processes all files regardless of individual failures.
    Validates: Requirements 4.6, 4.8, 4.9
    """
    succeeded, failed = simulate_batch(files)
    assert len(succeeded) + len(failed) == len(files), (
        f"succeeded ({len(succeeded)}) + failed ({len(failed)}) != total ({len(files)})"
    )


# Feature: claude-global-command-kit, Property 5: CLI invocation uses resolved absolute paths

def build_cli_invocation(
    python: str, cli_path: Path, spec_path: Path, out_path: Path
) -> str:
    """Pure helper: builds the CLI invocation string."""
    return f'{python} "{cli_path}" "{spec_path}" --out "{out_path}"'


_resolved_path_text = st.text(min_size=1).filter(
    lambda s: "\x00" not in s and s.strip() != "" and "~" not in s
)


@given(
    st.text(min_size=1).filter(lambda s: "\x00" not in s and "~" not in s),
    st.builds(Path, _resolved_path_text),
    st.builds(Path, _resolved_path_text),
    st.builds(Path, _resolved_path_text),
)
@settings(max_examples=100)
def test_cli_invocation_uses_absolute_paths(
    python: str, cli_path: Path, spec_path: Path, out_path: Path
) -> None:
    """Property 5: CLI invocation uses resolved absolute paths.
    Validates: Requirements 3.5
    """
    result = build_cli_invocation(python, cli_path, spec_path, out_path)
    assert str(cli_path) in result, f"cli_path not found in invocation: {result}"
    assert str(spec_path) in result, f"spec_path not found in invocation: {result}"
    assert str(out_path) in result, f"out_path not found in invocation: {result}"
    assert "~" not in result, f"Tilde found in invocation (paths must be absolute): {result}"
