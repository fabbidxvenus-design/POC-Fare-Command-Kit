"""Smoke tests — verify test infrastructure is functional.

Green here = conftest.py + fixtures + helpers all load cleanly.
Failures here = something fundamental is broken; do not proceed to phase 03+.

v3.0: template has 8 sheets (v7.1 reference), NOT 12. Extended sheets
(機能仕様, 振る舞い定義, SQL定義, 実装ノート) are no longer part of template.
"""
from __future__ import annotations

import pytest
from openpyxl import load_workbook

from tests.helpers.cell_snapshot import snapshot_workbook
from tests.helpers.fixture_loader import load_json, validate_sample_shape


@pytest.mark.unit
def test_template_path_exists(template_path):
    """template.xlsx is at the canonical location with v3.0 8-sheet layout."""
    assert template_path.exists()
    wb = load_workbook(template_path, keep_vba=False)
    assert len(wb.sheetnames) == 8, f"expected 8 sheets (v3.0), got {len(wb.sheetnames)}"


@pytest.mark.unit
def test_template_has_named_ranges(template_path):
    """Template should have ≥26 Named Ranges (v3.0 spec)."""
    wb = load_workbook(template_path, keep_vba=False)
    assert len(wb.defined_names) >= 26, (
        f"expected ≥26 Named Ranges (v3.0), got {len(wb.defined_names)}"
    )


@pytest.mark.unit
def test_template_no_images(template_path):
    """Template should have no embedded images (injector re-adds at runtime)."""
    wb = load_workbook(template_path, keep_vba=False)
    total_images = sum(
        len(wb[s]._images) if hasattr(wb[s], "_images") else 0
        for s in wb.sheetnames
    )
    assert total_images == 0, f"expected 0 images, got {total_images}"


@pytest.mark.unit
def test_schema_json_loads(schema_json):
    """template-schema.json loads and has required top-level keys."""
    assert "sheets" in schema_json
    assert "enums" in schema_json
    assert "cross_sheet_integrity" in schema_json
    # Schema still lists 12 sheet definitions (for parser reference),
    # but only 8 are WRITTEN by v3.0 injector. Both are acceptable.
    assert len(schema_json["sheets"]) >= 8


@pytest.mark.unit
def test_tmp_wb_is_mutable(tmp_wb):
    """Temp workbook copy can be mutated without affecting template."""
    tmp_path, wb = tmp_wb
    # v3.0 uses X column for cover static cells (was Q in v2)
    wb["表紙"]["X6"] = "TEST_VALUE"
    wb.save(tmp_path)
    # Reload and verify
    reloaded = load_workbook(tmp_path, keep_vba=False)
    assert reloaded["表紙"]["X6"].value == "TEST_VALUE"


@pytest.mark.unit
def test_snapshot_workbook_helper(template_path):
    """cell_snapshot helper returns dict[sheet][coord]=value."""
    wb = load_workbook(template_path, keep_vba=False)
    snap = snapshot_workbook(wb)
    assert "表紙" in snap
    assert len(snap) == 8  # v3.0 = 8 sheets
    # Cover page has a title
    assert snap["表紙"].get("A1") == "表紙"


@pytest.mark.unit
def test_fixture_loader_helpers():
    """fixture_loader.validate_sample_shape detects missing Document keys."""
    empty_doc = {"cover": {}}  # missing most keys
    missing = validate_sample_shape(empty_doc)
    assert "item_list" in missing
    assert "revision" in missing


@pytest.mark.unit
def test_sample_loader_driver_master(sample_loader):
    """sample_loader returns a Sample instance with md_path resolvable."""
    sample = sample_loader("DriverMaster")
    assert sample.md_path.exists()
    assert len(sample.md_text) > 100
