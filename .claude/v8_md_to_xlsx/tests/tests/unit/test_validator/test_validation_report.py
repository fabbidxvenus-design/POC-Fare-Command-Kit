"""Tests for validator/validation_report.py."""
from __future__ import annotations

import pytest

from validator.validation_report import Issue, ValidationReport


def _mk(id: str, sev: str) -> Issue:
    return Issue(id=id, severity=sev, sheet="テスト", field_path="x", message="m")


@pytest.mark.unit
class TestReportPassed:
    def test_empty_report_passes(self):
        assert ValidationReport().passed is True

    def test_info_only_passes(self):
        r = ValidationReport(issues=[_mk("I-1", "INFO")])
        assert r.passed is True

    def test_warning_only_passes(self):
        r = ValidationReport(issues=[_mk("W-1", "WARNING")])
        assert r.passed is True

    def test_error_fails(self):
        r = ValidationReport(issues=[_mk("E-1", "ERROR")])
        assert r.passed is False


@pytest.mark.unit
class TestCounts:
    def test_counts(self):
        r = ValidationReport(issues=[
            _mk("E-1", "ERROR"),
            _mk("E-2", "ERROR"),
            _mk("W-1", "WARNING"),
            _mk("I-1", "INFO"),
        ])
        assert r.error_count == 2
        assert r.warning_count == 1
        assert r.info_count == 1


@pytest.mark.unit
class TestSorting:
    def test_sorted_by_severity_then_id(self):
        r = ValidationReport(issues=[
            _mk("B", "INFO"),
            _mk("A", "ERROR"),
            _mk("C", "WARNING"),
            _mk("A", "WARNING"),
        ])
        sorted_list = r.sorted_issues()
        assert [i.id for i in sorted_list] == ["A", "A", "C", "B"]
        assert [i.severity for i in sorted_list] == ["ERROR", "WARNING", "WARNING", "INFO"]


@pytest.mark.unit
def test_add_and_extend():
    r = ValidationReport()
    r.add(_mk("E-1", "ERROR"))
    assert len(r.issues) == 1
    r.extend([_mk("W-1", "WARNING"), _mk("I-1", "INFO")])
    assert len(r.issues) == 3
