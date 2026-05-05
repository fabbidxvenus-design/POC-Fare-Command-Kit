"""Shared pytest fixtures for v8_md_to_xlsx test suite.

Provides:
- template_path: absolute Path to docs-template/template.xlsx
- tmp_wb: fresh copy of template in tmp_path, returned with loaded Workbook
- sample_loader: factory that returns Sample(md, expected_data, expected_cells)
- schema_json: parsed template-schema.json (loaded once per session)
"""
from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from openpyxl import load_workbook
from openpyxl.workbook.workbook import Workbook

# Repo paths — tests run from v8_md_to_xlsx dir
_THIS = Path(__file__).resolve()
_V8_ROOT = _THIS.parents[1]  # v8_md_to_xlsx/

TEMPLATE_PATH = _V8_ROOT / "docs-template/template.xlsx"
SCHEMA_PATH = _V8_ROOT / "docs-template/template-schema.json"
FIXTURES_DIR = _V8_ROOT / "tests/fixtures"
SAMPLES_DIR = FIXTURES_DIR / "samples"
DESIGN_SPECS_DIR = _V8_ROOT / "design-specs"


@dataclass
class Sample:
    """Test sample = paired MD input + expected data + expected cells."""
    name: str
    md_path: Path
    expected_data: dict[str, Any] | None
    expected_cells: dict[str, Any] | None

    @property
    def md_text(self) -> str:
        return self.md_path.read_text(encoding="utf-8-sig")


@pytest.fixture(scope="session")
def template_path() -> Path:
    """Absolute path to canonical template.xlsx. Session-scoped (read-only)."""
    assert TEMPLATE_PATH.exists(), f"Template missing: {TEMPLATE_PATH}"
    return TEMPLATE_PATH


@pytest.fixture(scope="session")
def schema_json() -> dict[str, Any]:
    """Parsed template-schema.json (SoT), loaded once per session."""
    assert SCHEMA_PATH.exists(), f"Schema missing: {SCHEMA_PATH}"
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


@pytest.fixture
def tmp_wb(template_path: Path, tmp_path: Path) -> tuple[Path, Workbook]:
    """Copy template to tmp_path, load it, return (path, workbook).

    Use for tests that mutate the workbook. Function-scoped — fresh copy per test.
    """
    dst = tmp_path / "template.xlsx"
    shutil.copy(template_path, dst)
    wb = load_workbook(dst, keep_vba=False)
    return dst, wb


@pytest.fixture
def sample_loader():
    """Return a callable that loads a Sample by name.

    Usage: `s = sample_loader('DriverMaster')` → Sample instance
    """
    def _load(name: str) -> Sample:
        md_path = DESIGN_SPECS_DIR / f"{name}-基本設計_v2.md"
        if not md_path.exists():
            raise FileNotFoundError(f"Sample MD not found: {md_path}")
        sample_dir = SAMPLES_DIR / name
        expected_data = None
        expected_cells = None
        if sample_dir.exists():
            ed_path = sample_dir / "expected-data.json"
            ec_path = sample_dir / "expected-cells.json"
            if ed_path.exists():
                expected_data = json.loads(ed_path.read_text(encoding="utf-8"))
            if ec_path.exists():
                expected_cells = json.loads(ec_path.read_text(encoding="utf-8"))
        return Sample(
            name=name,
            md_path=md_path,
            expected_data=expected_data,
            expected_cells=expected_cells,
        )
    return _load
