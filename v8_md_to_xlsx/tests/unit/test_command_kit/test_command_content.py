"""Unit tests for command file content invariants.
Feature: claude-global-command-kit
Requirements: 3.1, 3.4, 3.6, 3.7, 4.4, 4.5, 4.7, 4.8, 5.2
"""
from pathlib import Path

import pytest

_COMMANDS_DIR = Path(__file__).parents[3] / ".claude" / "commands"
_GENERATE_MD = _COMMANDS_DIR / "v8-generate.md"
_BATCH_MD = _COMMANDS_DIR / "v8-batch.md"


@pytest.fixture(scope="module")
def generate_content() -> str:
    return _GENERATE_MD.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def batch_content() -> str:
    return _BATCH_MD.read_text(encoding="utf-8")


# --- v8-generate.md ---

def test_generate_contains_numbered_list_instruction(generate_content: str) -> None:
    """Req 3.1: /v8-generate lists design specs as a numbered list."""
    assert "numbered list" in generate_content.lower() or "1." in generate_content, (
        "v8-generate.md should contain a numbered list instruction"
    )


def test_generate_contains_default_output_path_formula(generate_content: str) -> None:
    """Req 3.4: default output path uses out/<stem>.xlsx formula."""
    assert "stem" in generate_content and ".xlsx" in generate_content, (
        "v8-generate.md should contain the default output path formula (stem + .xlsx)"
    )


def test_generate_contains_v8root_not_found_error(generate_content: str) -> None:
    """Req 2.4 / 3.x: V8_Root not-found error message present."""
    assert "not found" in generate_content.lower() or "does not exist" in generate_content.lower(), (
        "v8-generate.md should contain V8_Root not-found error text"
    )


def test_generate_contains_venv_fallback_warning(generate_content: str) -> None:
    """Req 5.2: venv fallback warning present."""
    assert "falling back" in generate_content.lower() or "fallback" in generate_content.lower(), (
        "v8-generate.md should contain venv fallback warning text"
    )


# --- v8-batch.md ---

def test_batch_contains_confirmation_step(batch_content: str) -> None:
    """Req 4.4: batch requires explicit user confirmation."""
    assert "Proceed? (y/n)" in batch_content, (
        "v8-batch.md should contain 'Proceed? (y/n)' confirmation prompt"
    )


def test_batch_contains_progress_format(batch_content: str) -> None:
    """Req 4.7: batch shows [i/N] Processing: progress."""
    assert "[i/N] Processing:" in batch_content, (
        "v8-batch.md should contain '[i/N] Processing:' progress format"
    )


def test_batch_contains_cancelled_text(batch_content: str) -> None:
    """Req 4.5: batch shows cancellation message."""
    assert "Batch cancelled." in batch_content, (
        "v8-batch.md should contain 'Batch cancelled.' text"
    )


def test_batch_contains_summary_format(batch_content: str) -> None:
    """Req 4.8: batch shows 'Batch complete:' summary."""
    assert "Batch complete:" in batch_content, (
        "v8-batch.md should contain 'Batch complete:' summary format"
    )


def test_batch_runs_conversions_in_parallel(batch_content: str) -> None:
    """Batch command runs up to 6 generate processes concurrently."""
    assert "ThreadPoolExecutor" in batch_content
    assert "max_workers=6" in batch_content
    assert "Run conversions in parallel" in batch_content
    assert "Run conversions sequentially" not in batch_content


def test_batch_contains_v8root_not_found_error(batch_content: str) -> None:
    """Req 2.4: V8_Root not-found error message present in batch."""
    assert "not found" in batch_content.lower() or "does not exist" in batch_content.lower(), (
        "v8-batch.md should contain V8_Root not-found error text"
    )


def test_batch_contains_venv_fallback_warning(batch_content: str) -> None:
    """Req 5.2: venv fallback warning present in batch."""
    assert "falling back" in batch_content.lower() or "fallback" in batch_content.lower(), (
        "v8-batch.md should contain venv fallback warning text"
    )
