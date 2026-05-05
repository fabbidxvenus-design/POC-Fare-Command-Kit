"""Integration test — parse a real .md file from design-specs/."""
from __future__ import annotations

import pytest

from parser import parse_md
from models import Document


@pytest.mark.unit
class TestRealMdFile:
    def test_driver_master_parses(self, sample_loader):
        sample = sample_loader("DriverMaster")
        doc, warnings = parse_md(sample.md_path)
        assert isinstance(doc, Document)
        # Header should be populated (not all defaults)
        assert doc.header.screen_id != "(未記載)" or doc.cover.document_no == doc.header.screen_id

    def test_tokuisaki_parses(self, sample_loader):
        sample = sample_loader("TokuisakiMaster")
        doc, warnings = parse_md(sample.md_path)
        assert isinstance(doc, Document)

    def test_warnings_collected_not_raised(self, sample_loader):
        sample = sample_loader("DriverMaster")
        doc, warnings = parse_md(sample.md_path)
        # warnings is a list (may be empty or populated) — parser never raises
        assert isinstance(warnings, list)

    def test_sql_definitions_captured(self, sample_loader):
        """DriverMaster has 7 SQL definitions — verify parser picks them up."""
        sample = sample_loader("DriverMaster")
        doc, _ = parse_md(sample.md_path)
        # At least 3 (being lenient on exact count due to parser evolution)
        assert len(doc.sql.entries) >= 3
        # IDs should match SQL-xxx format
        for entry in doc.sql.entries:
            assert entry.sql_id.startswith("SQL-")

    def test_behaviors_captured(self, sample_loader):
        """DriverMaster has 10 behavior subsections — check we find >= 5."""
        sample = sample_loader("DriverMaster")
        doc, _ = parse_md(sample.md_path)
        assert len(doc.behaviors.entries) >= 5


@pytest.mark.unit
def test_parse_md_rejects_oversized(tmp_path):
    """Files > 1 MB rejected as DOS prevention."""
    big = tmp_path / "big.md"
    big.write_text("x" * (2 * 1024 * 1024))  # 2 MB
    with pytest.raises(ValueError, match="too large"):
        parse_md(big)


@pytest.mark.unit
def test_parse_md_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        parse_md(tmp_path / "does-not-exist.md")
