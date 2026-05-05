"""Tests for parser/section_extractor.py."""
from __future__ import annotations

import pytest

from parser.section_extractor import find_section_range, find_subsections


SAMPLE_MD = """# Title

## 表紙
- **システム名**: TGC

## 改訂履歴
- 1.00

## 画面項目一覧

### 1.4 表示項目
前置きテキスト
#### 1.4.1 検索条件エリア
| NO | 項目 |
|---|---|
| 1 | 氏名 |
#### 1.4.2 一覧グリッド
| NO | 項目 |
|---|---|
| 1 | ID |

### 1.5 機能概要
終わり
""".strip().split("\n")


@pytest.mark.unit
class TestFindSectionRange:
    def test_finds_top_level_section(self):
        s, e = find_section_range(SAMPLE_MD, "表紙")
        assert s < e
        # First line of section should be `- **システム名**: TGC`
        assert "システム名" in SAMPLE_MD[s]

    def test_section_ends_at_next_header(self):
        s, e = find_section_range(SAMPLE_MD, "改訂履歴")
        block = SAMPLE_MD[s:e]
        # Should not include 画面項目一覧
        assert not any("画面項目一覧" in line for line in block)

    def test_missing_section_returns_zero(self):
        s, e = find_section_range(SAMPLE_MD, "存在しないセクション")
        assert s == e == 0

    def test_nested_subsection_found_by_name(self):
        s, e = find_section_range(SAMPLE_MD, "表示項目")
        assert s > 0


@pytest.mark.unit
class TestFindSubsections:
    def test_finds_4th_level_subsections(self):
        subs = find_subsections(SAMPLE_MD, "表示項目", subsection_level=4)
        assert "1.4.1 検索条件エリア" in subs
        assert "1.4.2 一覧グリッド" in subs
