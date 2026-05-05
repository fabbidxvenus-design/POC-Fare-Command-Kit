"""Tests for renderer/html_snapshot.py."""
from __future__ import annotations

import pytest
from openpyxl import Workbook

from renderer import render_html


@pytest.mark.unit
def test_render_produces_files(tmp_path):
    wb = Workbook()
    wb.active.title = "Sheet1"
    wb.active["A1"] = "Hello"
    wb.active["B1"] = "World"
    xlsx = tmp_path / "in.xlsx"
    wb.save(xlsx)

    out = tmp_path / "html"
    paths = render_html(xlsx, out)
    # 1 sheet file + 1 index
    assert len(paths) == 2
    assert any(p.name == "index.html" for p in paths)
    assert any(p.name == "Sheet1.html" for p in paths)
    assert all(p.exists() for p in paths)


@pytest.mark.unit
def test_cell_values_in_html(tmp_path):
    wb = Workbook()
    wb.active.title = "データ"
    wb.active["A1"] = "氏名"
    wb.active["B1"] = "山田太郎"
    xlsx = tmp_path / "jp.xlsx"
    wb.save(xlsx)
    out = tmp_path / "html"
    render_html(xlsx, out)
    content = (out / "データ.html").read_text(encoding="utf-8")
    assert "氏名" in content
    assert "山田太郎" in content
    assert "<table" in content


@pytest.mark.unit
def test_merged_cells_use_rowspan_colspan(tmp_path):
    wb = Workbook()
    wb.active.title = "Merges"
    wb.active["A1"] = "big cell"
    wb.active.merge_cells("A1:B2")
    xlsx = tmp_path / "m.xlsx"
    wb.save(xlsx)
    out = tmp_path / "html"
    render_html(xlsx, out)
    content = (out / "Merges.html").read_text(encoding="utf-8")
    assert 'rowspan="2"' in content
    assert 'colspan="2"' in content


@pytest.mark.unit
def test_html_escapes_unsafe_input(tmp_path):
    wb = Workbook()
    wb.active.title = "XSS"
    wb.active["A1"] = "<script>alert('x')</script>"
    xlsx = tmp_path / "xss.xlsx"
    wb.save(xlsx)
    out = tmp_path / "html"
    render_html(xlsx, out)
    content = (out / "XSS.html").read_text(encoding="utf-8")
    assert "<script>alert" not in content
    assert "&lt;script&gt;" in content


@pytest.mark.unit
def test_index_links_all_sheets(tmp_path):
    wb = Workbook()
    wb.active.title = "One"
    wb.create_sheet("Two")
    wb.create_sheet("Three")
    xlsx = tmp_path / "multi.xlsx"
    wb.save(xlsx)
    out = tmp_path / "html"
    render_html(xlsx, out)
    idx = (out / "index.html").read_text(encoding="utf-8")
    assert "One.html" in idx
    assert "Two.html" in idx
    assert "Three.html" in idx


@pytest.mark.unit
def test_full_template_renders(template_path, tmp_path):
    """End-to-end: render the real 8-sheet v3.0 template."""
    out = tmp_path / "template-html"
    paths = render_html(template_path, out)
    # 8 sheets + 1 index
    assert len(paths) == 9
