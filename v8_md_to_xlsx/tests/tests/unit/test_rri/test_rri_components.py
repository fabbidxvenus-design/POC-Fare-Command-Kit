"""Unit tests for RRI component modules."""
from __future__ import annotations

import pytest

from rri.llm_reviewer import (
    ClaudeSubagentReviewer,
    ReviewerRequest,
    StubReviewer,
    make_reviewer,
)
from rri.pipeline_result import PipelineResult, RRIConfig
from rri.repair_advisor import build_repair_prompt
from validator.validation_report import Issue


@pytest.mark.unit
class TestRRIConfig:
    def test_default_max_iterations_is_3(self):
        assert RRIConfig().max_iterations == 3

    def test_default_reviewer_is_none_stub(self):
        assert RRIConfig().reviewer_provider == "none"


@pytest.mark.unit
class TestPipelineResult:
    def test_default_status_is_failed(self):
        r = PipelineResult(status="FAILED_PARSE")
        assert r.succeeded is False

    def test_success_flag(self):
        r = PipelineResult(status="SUCCESS")
        assert r.succeeded is True


@pytest.mark.unit
class TestStubReviewer:
    def test_returns_cannot_repair(self):
        rev = StubReviewer()
        req = ReviewerRequest(document={}, issues=[], schema_excerpt="")
        resp = rev.review(req)
        assert resp.status == "CANNOT_REPAIR"
        assert resp.patched_document is None


@pytest.mark.unit
class TestMakeReviewer:
    def test_none_provider(self):
        assert isinstance(make_reviewer("none"), StubReviewer)

    def test_claude_subagent_provider(self):
        assert isinstance(make_reviewer("claude-subagent"), ClaudeSubagentReviewer)

    def test_claude_api_removed(self):
        """Per validated decision 2026-04-09, claude-api is REMOVED."""
        with pytest.raises(ValueError, match="claude-api removed"):
            make_reviewer("claude-api")

    def test_unknown_provider(self):
        with pytest.raises(ValueError):
            make_reviewer("unknown")


@pytest.mark.unit
class TestRepairAdvisor:
    def test_build_prompt_summarizes_errors_only(self):
        issues = [
            Issue(id="E1", severity="ERROR", sheet="s", field_path="x", message="m1"),
            Issue(id="W1", severity="WARNING", sheet="s", field_path="y", message="m2"),
            Issue(id="I1", severity="INFO", sheet="s", field_path="z", message="m3"),
        ]
        prompt = build_repair_prompt({"key": "value"}, issues)
        # Only ERROR issues should appear in summary
        assert len(prompt.issues_summary) == 1
        assert prompt.issues_summary[0]["id"] == "E1"

    def test_prompt_preserves_japanese(self):
        doc = {"name": "テスト画面"}
        issues = [Issue(id="E1", severity="ERROR", sheet="表紙",
                        field_path="x", message="エラー")]
        prompt = build_repair_prompt(doc, issues)
        assert "テスト画面" in prompt.document_json
        assert "エラー" in prompt.issues_summary[0]["message"]
