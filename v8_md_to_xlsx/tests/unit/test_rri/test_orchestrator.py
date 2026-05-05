"""End-to-end orchestrator tests — verify RRI loop respects hard cap."""
from __future__ import annotations

import pytest

from rri import RRIConfig, run_pipeline


@pytest.mark.unit
class TestRunPipeline:
    def test_parse_stage_captured_on_missing_file(self, template_path, tmp_path):
        """Missing MD → FAILED_PARSE."""
        result = run_pipeline(
            md_path=tmp_path / "does-not-exist.md",
            template_path=template_path,
            output_path=tmp_path / "out.xlsx",
        )
        assert result.status == "FAILED_PARSE"

    def test_driver_master_reaches_inject_stage(self, template_path, sample_loader, tmp_path):
        """Real MD → reaches inject (even if post-validate fails on MVP leaks).

        Verifies parser + validator + injector wire together. Stub reviewer
        means loop cannot repair, so result will be FAILED_MAX_ITERS (due to
        placeholder leaks) OR SUCCESS if no validation errors and MVP injector
        happens to pass post-validation (unlikely due to leaks).
        """
        sample = sample_loader("DriverMaster")
        result = run_pipeline(
            md_path=sample.md_path,
            template_path=template_path,
            output_path=tmp_path / "driver-master.xlsx",
            config=RRIConfig(max_iterations=3, reviewer_provider="none"),
        )
        # Pipeline must always return a result; never raise
        assert result.status in ("SUCCESS", "FAILED_MAX_ITERS", "FAILED_INJECT")
        assert result.iter_count >= 1
        # At least the VALIDATE stage iterations should be recorded
        stages = [it.stage for it in result.iterations]
        assert "VALIDATE" in stages

    def test_max_iter_hard_cap_respected(self, template_path, sample_loader, tmp_path):
        """Loop must not exceed RRIConfig.max_iterations."""
        sample = sample_loader("DriverMaster")
        result = run_pipeline(
            md_path=sample.md_path,
            template_path=template_path,
            output_path=tmp_path / "out.xlsx",
            config=RRIConfig(max_iterations=2, reviewer_provider="none"),
        )
        # Hard cap = 2; result.iter_count must not exceed it
        assert result.iter_count <= 2

    def test_iteration_log_dir_creates_files(self, template_path, sample_loader, tmp_path):
        """When iteration_log_dir set, each iteration dumps state."""
        sample = sample_loader("DriverMaster")
        log_dir = tmp_path / "iter-logs"
        run_pipeline(
            md_path=sample.md_path,
            template_path=template_path,
            output_path=tmp_path / "out.xlsx",
            config=RRIConfig(
                max_iterations=1,
                reviewer_provider="none",
                iteration_log_dir=log_dir,
            ),
        )
        # Log dir should exist; may have iter_01.json if inject+post_val ran
        assert log_dir.exists()
