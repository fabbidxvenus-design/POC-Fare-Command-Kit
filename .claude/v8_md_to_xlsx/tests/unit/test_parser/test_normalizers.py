"""Tests for parser/normalizers.py."""
from __future__ import annotations

import pytest

from parser.normalizers import (
    normalize_line_endings,
    normalize_text,
    strip_bom,
    zenkaku_to_hankaku_ascii,
)


@pytest.mark.unit
class TestStripBom:
    def test_strips_leading_bom(self):
        assert strip_bom("\ufeff# header") == "# header"

    def test_no_bom_unchanged(self):
        assert strip_bom("# header") == "# header"


@pytest.mark.unit
class TestLineEndings:
    def test_crlf_to_lf(self):
        assert normalize_line_endings("a\r\nb\r\nc") == "a\nb\nc"

    def test_cr_to_lf(self):
        assert normalize_line_endings("a\rb\rc") == "a\nb\nc"

    def test_already_lf(self):
        assert normalize_line_endings("a\nb\nc") == "a\nb\nc"


@pytest.mark.unit
class TestZenkakuHankaku:
    def test_digits(self):
        assert zenkaku_to_hankaku_ascii("画面ID: ００１") == "画面ID: 001"

    def test_letters(self):
        assert zenkaku_to_hankaku_ascii("ＴＥＳＴ") == "TEST"

    def test_preserves_kanji_numerals(self):
        # 一, 二, 三 are kanji numerals, NOT full-width ASCII
        assert zenkaku_to_hankaku_ascii("一二三") == "一二三"

    def test_mixed_content(self):
        # Full-width digits convert; full-width period (．) is punctuation, not in scope
        assert zenkaku_to_hankaku_ascii("TGC１.０.０ システム") == "TGC1.0.0 システム"

    def test_fullwidth_period_preserved(self):
        # Per phase-04 spec: only ASCII-range (0-9, A-Z, a-z) converted;
        # full-width punctuation (．，；：) intentionally preserved
        assert zenkaku_to_hankaku_ascii("１．０") == "1．0"


@pytest.mark.unit
def test_normalize_text_full_pipeline():
    raw = "\ufeff画面ID: ０００１\r\nversion: １.00"
    assert normalize_text(raw) == "画面ID: 0001\nversion: 1.00"
