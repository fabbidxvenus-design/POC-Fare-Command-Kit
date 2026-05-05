"""Tests for capturer/orchestrator.py.

Feature: auto-capture-screenshot
Property 8: retry ≤ 3 times.
Unit tests: force flag, CaptureRunError, flow.
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch, call

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from hypothesis import given, settings, HealthCheck
from hypothesis import strategies as st

from capturer.orchestrator import CaptureOrchestrator
from capturer.models import SectionCapturePlan, CaptureResult
from capturer.exceptions import CaptureRunError


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_plan(index: int, name: str = "section") -> SectionCapturePlan:
    return SectionCapturePlan(
        index=index,
        name=name,
        slug=f"s{index}-{name}",
        items=[f"item{i}" for i in range(3)],
        scroll_selector=None,
        excel_order=index,
    )


def _make_orchestrator(screen_map=None):
    sm = MagicMock()
    sm.__enter__ = lambda s: s
    sm.__exit__ = MagicMock(return_value=False)
    sm.vite_port = 5173

    bd = MagicMock()
    bd.__enter__ = lambda s: s
    bd.__exit__ = MagicMock(return_value=False)

    reader = MagicMock()
    annotator = MagicMock()

    orch = CaptureOrchestrator(
        server_manager=sm,
        browser_driver=bd,
        reader=reader,
        annotator=annotator,
        screen_map=screen_map or {"TestScreen": "/test"},
    )
    return orch, sm, bd, reader, annotator


# ---------------------------------------------------------------------------
# Property 8: retry ≤ 3 times
# Validates: Requirements 7.1, 7.2
# ---------------------------------------------------------------------------

@given(fail_count=st.integers(1, 10))
@settings(max_examples=20, suppress_health_check=[HealthCheck.function_scoped_fixture])
def test_capture_with_retry_max_3(fail_count):
    """Feature: auto-capture-screenshot, Property 8: retry ≤ 3
    Validates: Requirements 7.1, 7.2

    For any number of consecutive failures, _capture_with_retry() must
    attempt at most MAX_RETRIES (3) times and return False.
    """
    orch, _, bd, _, _ = _make_orchestrator()
    # Patch sleep to avoid delays
    with patch("capturer.orchestrator.time.sleep"):
        attempt_count = 0

        def always_fail(*args, **kwargs):
            nonlocal attempt_count
            attempt_count += 1
            raise TimeoutError("simulated failure")

        bd.screenshot.side_effect = always_fail
        plan = _make_plan(0)
        result = orch._capture_with_retry(plan, Path("/fake/s0.png"))

    assert result is False
    assert attempt_count <= CaptureOrchestrator.MAX_RETRIES


# ---------------------------------------------------------------------------
# Unit tests: force=False skips existing files
# Validates: Requirements 8.5
# ---------------------------------------------------------------------------

def test_run_skips_existing_file_when_force_false(tmp_path):
    orch, _, bd, reader, _ = _make_orchestrator()
    plan = _make_plan(0, "overview")
    reader.read.return_value = [plan]
    reader._extract_screen_name.return_value = "TestScreen"

    # Pre-create the output file matching the slug pattern
    out_file = tmp_path / f"{plan.slug}.png"
    out_file.write_bytes(b"fake png")

    orch.run(tmp_path / "fake.md", tmp_path, force=False)

    # screenshot should NOT be called since file exists
    bd.screenshot.assert_not_called()


# ---------------------------------------------------------------------------
# Unit tests: CaptureRunError when all sections fail
# Validates: Requirements 7.4
# ---------------------------------------------------------------------------

def test_run_raises_capture_run_error_when_all_fail(tmp_path):
    orch, _, bd, reader, _ = _make_orchestrator()
    plans = [_make_plan(0, "overview"), _make_plan(1, "search")]
    reader.read.return_value = plans
    reader._extract_screen_name.return_value = "TestScreen"

    with patch("capturer.orchestrator.time.sleep"):
        bd.screenshot.side_effect = Exception("always fails")
        try:
            orch.run(tmp_path / "fake.md", tmp_path, force=True)
            assert False, "Expected CaptureRunError"
        except CaptureRunError as e:
            assert "TestScreen" in str(e)


# ---------------------------------------------------------------------------
# Unit tests: graceful degradation — one failure doesn't stop run
# Validates: Requirements 7.2, 7.3
# ---------------------------------------------------------------------------

def test_run_continues_after_single_section_failure(tmp_path):
    orch, _, bd, reader, _ = _make_orchestrator()
    plans = [_make_plan(0, "overview"), _make_plan(1, "search"), _make_plan(2, "grid")]
    reader.read.return_value = plans
    reader._extract_screen_name.return_value = "TestScreen"

    call_count = [0]

    def fail_first_then_succeed(*args, **kwargs):
        call_count[0] += 1
        if call_count[0] <= CaptureOrchestrator.MAX_RETRIES:
            raise Exception("fail S0")
        # S1 and S2 succeed

    bd.screenshot.side_effect = fail_first_then_succeed

    with patch("capturer.orchestrator.time.sleep"):
        result = orch.run(tmp_path / "fake.md", tmp_path, force=True)

    # S0 failed, S1 and S2 succeeded
    assert 0 in result.failed
    assert result.success_count >= 1
