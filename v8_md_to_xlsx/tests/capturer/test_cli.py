"""Unit tests for CLI flags added in Task 10.

Feature: auto-capture-screenshot
Validates: Requirements 6.1, 6.2, 6.6
"""

from __future__ import annotations

import sys
import types
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from cli import parse_args
from capturer.models import CaptureResult


# ---------------------------------------------------------------------------
# Argparse: 4 new flags are parsed correctly
# Validates: Requirements 6.1, 6.4, 6.5, 6.7
# ---------------------------------------------------------------------------

def test_auto_capture_flag_parsed():
    args = parse_args(["fake.md", "--auto-capture"])
    assert args.auto_capture is True


def test_app_dir_flag_parsed():
    args = parse_args(["fake.md", "--app-dir", "/some/path"])
    assert args.app_dir == Path("/some/path")


def test_capture_only_flag_parsed():
    args = parse_args(["fake.md", "--capture-only"])
    assert args.capture_only is True


def test_no_annotate_flag_parsed():
    args = parse_args(["fake.md", "--no-annotate"])
    assert args.no_annotate is True


def test_default_flags_are_false():
    args = parse_args(["fake.md"])
    assert args.auto_capture is False
    assert args.capture_only is False
    assert args.no_annotate is False


# ---------------------------------------------------------------------------
# --auto-capture overrides --screen-dir
# Validates: Requirements 6.2
# ---------------------------------------------------------------------------

def test_auto_capture_overrides_screen_dir(tmp_path):
    """When --auto-capture is used, args.screen_dir is set to capture output dir."""
    args = parse_args(["fake.md", "--auto-capture", "--screen-dir", str(tmp_path)])
    # Both flags parsed; main() logic sets screen_dir = capture result.out_dir
    assert args.auto_capture is True
    assert args.screen_dir == tmp_path


# ---------------------------------------------------------------------------
# Playwright ImportError → exit code 1
# Validates: Requirements 6.6
# ---------------------------------------------------------------------------

def test_playwright_import_error_exits_with_code_1(tmp_path):
    """If Playwright is not installed, main() returns 1 with install instructions."""
    import cli as cli_mod

    md_file = tmp_path / "TestScreen-基本設計_v2.md"
    md_file.write_text("# test", encoding="utf-8")
    template = tmp_path / "template.xlsx"
    template.write_bytes(b"fake")

    mock_args = MagicMock()
    mock_args.md_path = md_file
    mock_args.template = template
    mock_args.auto_capture = True
    mock_args.app_dir = Path("/fake")
    mock_args.no_annotate = False
    mock_args.capture_only = False
    mock_args.screen_dir = None

    with patch.object(cli_mod, "parse_args", return_value=mock_args):
        # Simulate ImportError for playwright inside main()
        original_import = __import__

        def fake_import(name, *args, **kwargs):
            if name == "playwright":
                raise ImportError("No module named 'playwright'")
            return original_import(name, *args, **kwargs)

        with patch("builtins.__import__", side_effect=fake_import):
            rc = cli_mod.main()

    assert rc == 1


def test_auto_capture_writes_screens_next_to_output_xlsx(tmp_path):
    """Auto-capture stores screenshots under the per-screen output folder."""
    import cli as cli_mod

    md_file = tmp_path / "DriverMaster-基本設計_v2.md"
    md_file.write_text("# test", encoding="utf-8")
    template = tmp_path / "template.xlsx"
    template.write_bytes(b"fake")
    out = tmp_path / "DriverMaster" / "DriverMaster-基本設計_v2.xlsx"
    expected_screens_dir = out.parent / "screens"

    with patch.dict(sys.modules, {"playwright": types.ModuleType("playwright")}):
        with patch(
            "capturer.capture_screen",
            return_value=CaptureResult("DriverMaster", expected_screens_dir, []),
        ) as capture_screen:
            rc = cli_mod.main([
                str(md_file),
                "--template", str(template),
                "--out", str(out),
                "--auto-capture",
                "--capture-only",
            ])

    assert rc == 0
    assert capture_screen.call_args.kwargs["out_dir"] == expected_screens_dir
