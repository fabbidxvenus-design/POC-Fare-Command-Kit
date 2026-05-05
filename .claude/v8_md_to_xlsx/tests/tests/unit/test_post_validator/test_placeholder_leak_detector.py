"""Tests for post_validator/placeholder_leak_detector.py.

Critical: this detector is the safety net for the phase-01 decision to use
3 placeholder rows per data table. Any bug in injector that misses a cell
will produce a placeholder leak — this detector MUST catch it.
"""
from __future__ import annotations

import pytest
from openpyxl import Workbook

from post_validator.placeholder_leak_detector import detect_placeholder_leaks


@pytest.mark.unit
def test_no_leak_on_clean_workbook(tmp_path):
    wb = Workbook()
    ws = wb.active
    ws["A1"] = "clean data"
    ws["B1"] = 42
    path = tmp_path / "clean.xlsx"
    wb.save(path)
    issues = detect_placeholder_leaks(path)
    assert issues == []


@pytest.mark.unit
def test_detects_single_leak(tmp_path):
    wb = Workbook()
    ws = wb.active
    ws["A1"] = "{{item_name_1}}"
    path = tmp_path / "leaky.xlsx"
    wb.save(path)
    issues = detect_placeholder_leaks(path)
    assert len(issues) == 1
    assert issues[0].severity == "ERROR"
    assert issues[0].id == "LEAK-001"
    assert "A1" in issues[0].field_path


@pytest.mark.unit
def test_detects_multiple_leaks_across_sheets(tmp_path):
    wb = Workbook()
    ws1 = wb.active
    ws1.title = "Sheet1"
    ws2 = wb.create_sheet("Sheet2")
    ws1["A1"] = "{{x}}"
    ws2["B3"] = "{{y}}"
    ws2["C4"] = "normal"
    path = tmp_path / "multi.xlsx"
    wb.save(path)
    issues = detect_placeholder_leaks(path)
    assert len(issues) == 2
    sheets = {i.sheet for i in issues}
    assert sheets == {"Sheet1", "Sheet2"}


@pytest.mark.unit
def test_detects_partial_placeholder(tmp_path):
    """Even `{{` without closing is flagged — safer false-positive than miss."""
    wb = Workbook()
    ws = wb.active
    ws["A1"] = "prefix {{ missing close"
    ws["A2"] = "trailing }}"
    path = tmp_path / "partial.xlsx"
    wb.save(path)
    issues = detect_placeholder_leaks(path)
    assert len(issues) == 2


@pytest.mark.unit
def test_ignores_numeric_and_none(tmp_path):
    wb = Workbook()
    ws = wb.active
    ws["A1"] = 42
    ws["A2"] = 3.14
    ws["A3"] = None
    path = tmp_path / "numeric.xlsx"
    wb.save(path)
    issues = detect_placeholder_leaks(path)
    assert issues == []
