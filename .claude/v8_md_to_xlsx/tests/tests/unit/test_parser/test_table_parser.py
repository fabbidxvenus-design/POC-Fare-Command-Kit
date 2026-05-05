"""Tests for parser/table_parser.py."""
from __future__ import annotations

import pytest

from parser.table_parser import parse_md_tables


@pytest.mark.unit
class TestSimpleTable:
    def test_2x2_table(self):
        lines = [
            "| NO | 項目名 |",
            "| --- | --- |",
            "| 1 | 氏名 |",
            "| 2 | 住所 |",
        ]
        tables = parse_md_tables(lines)
        assert len(tables) == 1
        assert tables[0] == [
            {"NO": "1", "項目名": "氏名"},
            {"NO": "2", "項目名": "住所"},
        ]


@pytest.mark.unit
class TestHtmlEntities:
    def test_unescapes_lt_gt(self):
        lines = [
            "| key | value |",
            "|---|---|",
            "| model | List&lt;UserModel&gt; |",
        ]
        tables = parse_md_tables(lines)
        assert tables[0][0]["value"] == "List<UserModel>"


@pytest.mark.unit
class TestMultipleTables:
    def test_two_tables_separated_by_blank_line(self):
        lines = [
            "| A | B |",
            "|---|---|",
            "| 1 | 2 |",
            "",
            "| C | D |",
            "|---|---|",
            "| x | y |",
        ]
        tables = parse_md_tables(lines)
        assert len(tables) == 2
        assert tables[0][0] == {"A": "1", "B": "2"}
        assert tables[1][0] == {"C": "x", "D": "y"}


@pytest.mark.unit
class TestEdgeCases:
    def test_empty_input(self):
        assert parse_md_tables([]) == []

    def test_no_tables(self):
        assert parse_md_tables(["just text", "more text"]) == []

    def test_row_with_missing_cells_ignored(self):
        lines = [
            "| NO | Name | Age |",
            "|---|---|---|",
            "| 1 | Alice | 30 |",
            "| 2 | Bob |",  # missing Age — should be skipped
        ]
        tables = parse_md_tables(lines)
        # First row kept; second row skipped due to cell count mismatch
        assert len(tables[0]) == 1
        assert tables[0][0]["Name"] == "Alice"
