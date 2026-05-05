"""Tests for cli.py entry point."""
from __future__ import annotations

import pytest

from cli import main, parse_args


@pytest.mark.unit
class TestParseArgs:
    def test_minimal_args(self, tmp_path):
        md = tmp_path / "x.md"
        md.touch()
        args = parse_args([str(md)])
        assert args.md_path == md
        assert args.max_iter == 3
        assert args.reviewer == "none"

    def test_verbose_flag(self, tmp_path):
        md = tmp_path / "x.md"
        args = parse_args([str(md), "-v"])
        assert args.verbose is True

    def test_reviewer_choices(self, tmp_path):
        md = tmp_path / "x.md"
        args = parse_args([str(md), "--reviewer", "claude-subagent"])
        assert args.reviewer == "claude-subagent"

    def test_reviewer_rejects_claude_api(self, tmp_path):
        md = tmp_path / "x.md"
        with pytest.raises(SystemExit):
            parse_args([str(md), "--reviewer", "claude-api"])


@pytest.mark.unit
class TestMainExitCode:
    def test_missing_md_returns_2(self, tmp_path, capsys):
        exit_code = main([
            str(tmp_path / "missing.md"),
            "--template", str(tmp_path / "template.xlsx"),
            "--out", str(tmp_path / "out.xlsx"),
        ])
        assert exit_code == 2

    def test_missing_template_returns_2(self, tmp_path):
        md = tmp_path / "x.md"
        md.write_text("# test")
        exit_code = main([
            str(md),
            "--template", str(tmp_path / "missing.xlsx"),
            "--out", str(tmp_path / "out.xlsx"),
        ])
        assert exit_code == 2

    def test_real_md_completes(self, template_path, sample_loader, tmp_path):
        """CLI runs end-to-end on a real sample — may fail due to MVP leaks."""
        sample = sample_loader("DriverMaster")
        exit_code = main([
            str(sample.md_path),
            "--template", str(template_path),
            "--out", str(tmp_path / "out.xlsx"),
            "--max-iter", "1",
        ])
        # Exit code should be 0 (success) or 1 (failed_max_iters) — never crash
        assert exit_code in (0, 1)
