"""Bug Condition Exploration Test - Property 1: find_field_bboxes() Field Matching

Tests that find_field_bboxes() correctly matches MD field names to DOM elements
even when terminology differs. This test is EXPECTED TO FAIL on unfixed code.

Failure confirms the bug exists:
  - "得意先名" (MD) vs "業者名" (DOM) → no match (completely different words)
  - "出社時間" (MD) vs "標準出社時間" (DOM) → partial match score below threshold
  - "ドライバーCD" (MD) vs placeholder "例: DRV001" (DOM) → no label text available

**Validates: Requirements 1.1, 1.2, 1.3, 1.4**
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from hypothesis import given, settings, HealthCheck
from hypothesis import strategies as st

sys.path.insert(0, str(Path(__file__).parent.parent))

from capturer.browser_driver import BrowserDriver
from capturer.models import FieldBBox


# ---------------------------------------------------------------------------
# Helper: build a BrowserDriver with a mocked Playwright page
# ---------------------------------------------------------------------------

def _make_driver(dom_elements: list[dict]) -> BrowserDriver:
    """Return a BrowserDriver whose page.evaluate() returns dom_elements."""
    driver = BrowserDriver()
    mock_page = MagicMock()
    mock_page.evaluate.return_value = dom_elements
    driver._page = mock_page
    return driver


# ---------------------------------------------------------------------------
# DOM element factory helpers
# ---------------------------------------------------------------------------

def _label_element(label_text: str, x: int, y: int, w: int = 200, h: int = 32) -> dict:
    """Simulate a form-item input with an Ant Design label."""
    return {
        "texts": [label_text],
        "bbox": {"x": x, "y": y, "width": w, "height": h},
    }


def _aria_element(aria_label: str, x: int, y: int, w: int = 200, h: int = 32) -> dict:
    """Simulate a datagrid column header with aria-label."""
    return {
        "texts": [aria_label],
        "bbox": {"x": x, "y": y, "width": w, "height": h},
    }


def _placeholder_element(placeholder: str, x: int, y: int, w: int = 200, h: int = 32) -> dict:
    """Simulate an input with only a placeholder (no label)."""
    return {
        "texts": [placeholder],
        "bbox": {"x": x, "y": y, "width": w, "height": h},
    }


# ---------------------------------------------------------------------------
# Test Case 1: TokuisakiMaster — placeholder-only form (no label text)
#
# MD field names: "得意先コード", "得意先名", "郵便番号"
# DOM: inputs with only placeholder text like "例: T001", "例: 株式会社〇〇", "例: 123-4567"
#
# partial_ratio("得意先コード", "例: T001") ≈ 0.0 → NO MATCH
# partial_ratio("得意先名", "例: 株式会社〇〇") ≈ 0.0 → NO MATCH
# The unfixed code returns empty list — all fields skipped.
# The fixed code MUST match all fields using field order fallback.
# ---------------------------------------------------------------------------

def test_tokuisaki_master_placeholder_only_form():
    """Bug Condition 1.1 + 1.2: TokuisakiMaster edit form with placeholder-only inputs.

    The edit form has no label text — only placeholder text like "例: T001".
    MD field names have zero semantic overlap with placeholder text.
    partial_ratio("得意先コード", "例: T001") = 0.0 < threshold 0.4 → no match.

    Fixed code MUST return 3 FieldBBox objects using field order fallback.

    **Validates: Requirements 1.1, 1.2, 1.4**
    """
    # DOM has only placeholder text — no label, no aria-label
    dom_elements = [
        _placeholder_element("例: T001", x=150, y=60),
        _placeholder_element("例: 株式会社〇〇", x=150, y=110),
        _placeholder_element("例: 123-4567", x=150, y=160),
    ]
    driver = _make_driver(dom_elements)

    result = driver.find_field_bboxes(
        section_selector=None,
        field_names=["得意先コード", "得意先名", "郵便番号"],
        confidence_threshold=0.4,
    )

    # ASSERTION: fixed code must match all 3 fields using field order fallback
    # This FAILS on unfixed code (result is empty list — no fuzzy match possible)
    assert len(result) == 3, (
        f"BUG CONFIRMED: find_field_bboxes() returned {len(result)} matches for "
        f"['得意先コード', '得意先名', '郵便番号'] against DOM placeholders "
        f"['例: T001', '例: 株式会社〇〇', '例: 123-4567']. "
        f"Expected 3 matches. The unfixed code cannot match MD field names to "
        f"placeholder text like '例: T001' — no semantic overlap."
    )
    assert result[0].field_name == "得意先コード"
    assert result[1].field_name == "得意先名"
    assert result[2].field_name == "郵便番号"


# ---------------------------------------------------------------------------
# Test Case 2: DriverMaster Edit Form — all fields have placeholder-only text
#
# MD field names: "ドライバーCD", "ドライバー名", "出社時間"
# DOM: inputs with only placeholder text like "例: DRV001", "例: 山田太郎", "例: 09:00"
#
# partial_ratio("ドライバーCD", "例: DRV001") = 0.18 → NO MATCH
# partial_ratio("ドライバー名", "例: 山田太郎") = 0.0 → NO MATCH
# partial_ratio("出社時間", "例: 09:00") = 0.0 → NO MATCH
# The unfixed code returns empty list — all fields skipped.
# ---------------------------------------------------------------------------

def test_driver_master_edit_form_all_placeholders():
    """Bug Condition 1.2: DriverMaster edit form — all inputs have placeholder-only text.

    MD field names have no semantic overlap with placeholder text like "例: DRV001".
    The unfixed code returns 0 matches for all 3 fields.

    Fixed code MUST return 3 FieldBBox objects using field order fallback.

    **Validates: Requirements 1.2, 1.3, 1.4**
    """
    # DOM has only placeholder text — no label, no aria-label
    dom_elements = [
        _placeholder_element("例: DRV001", x=150, y=60),
        _placeholder_element("例: 山田太郎", x=150, y=110),
        _placeholder_element("例: 09:00", x=150, y=160),
    ]
    driver = _make_driver(dom_elements)

    result = driver.find_field_bboxes(
        section_selector=None,
        field_names=["ドライバーCD", "ドライバー名", "出社時間"],
        confidence_threshold=0.4,
    )

    # ASSERTION: fixed code must match all 3 fields using field order fallback
    # This FAILS on unfixed code (result is empty list)
    assert len(result) == 3, (
        f"BUG CONFIRMED: find_field_bboxes() returned {len(result)} matches for "
        f"['ドライバーCD', 'ドライバー名', '出社時間'] against DOM placeholders "
        f"['例: DRV001', '例: 山田太郎', '例: 09:00']. "
        f"Expected 3 matches. The unfixed code cannot match MD field names to "
        f"placeholder text — no semantic overlap."
    )
    assert result[0].field_name == "ドライバーCD"
    assert result[1].field_name == "ドライバー名"
    assert result[2].field_name == "出社時間"


# ---------------------------------------------------------------------------
# Test Case 3: DriverMaster Edit Form — placeholder-only (no label text)
#
# MD field name: "ドライバーCD"
# DOM: input with placeholder "例: DRV001" only (no label, no aria-label)
#
# partial_ratio("ドライバーCD", "例: DRV001") ≈ 0.0 (completely different)
# The unfixed code will NOT match this field → returns empty list.
# ---------------------------------------------------------------------------

def test_driver_master_edit_form_placeholder_only():
    """Bug Condition 1.2: MD field "ドライバーCD" vs DOM placeholder "例: DRV001".

    The edit form has no label text — only placeholder text.
    partial_ratio("ドライバーCD", "例: DRV001") ≈ 0.0 → no match.

    Fixed code MUST return 1 FieldBBox for "ドライバーCD" using field order fallback.

    **Validates: Requirements 1.2, 1.4**
    """
    # DOM has only placeholder text — no label, no aria-label
    dom_elements = [
        _placeholder_element("例: DRV001", x=150, y=60),
        _placeholder_element("例: 山田太郎", x=150, y=110),
        _placeholder_element("例: 090-1234-5678", x=150, y=160),
    ]
    driver = _make_driver(dom_elements)

    result = driver.find_field_bboxes(
        section_selector=None,
        field_names=["ドライバーCD", "ドライバー名", "電話番号"],
        confidence_threshold=0.4,
    )

    # ASSERTION: fixed code must match all 3 fields using field order fallback
    # This FAILS on unfixed code (result is empty list — no fuzzy match possible)
    assert len(result) == 3, (
        f"BUG CONFIRMED: find_field_bboxes() returned {len(result)} matches for "
        f"['ドライバーCD', 'ドライバー名', '電話番号'] against DOM placeholders "
        f"['例: DRV001', '例: 山田太郎', '例: 090-1234-5678']. "
        f"Expected 3 matches. The unfixed code cannot match MD field names to "
        f"placeholder text like '例: DRV001' — no semantic overlap."
    )
    # Verify fields are matched in order (field order fallback)
    assert result[0].field_name == "ドライバーCD"
    assert result[1].field_name == "ドライバー名"
    assert result[2].field_name == "電話番号"


# ---------------------------------------------------------------------------
# Test Case 4: Mixed scenario — some fields match, some don't
#
# Simulates a real screen where some MD fields match DOM labels and some don't.
# The unfixed code returns partial results (only matched fields).
# The fixed code must return all fields using fallback strategies.
# ---------------------------------------------------------------------------

def test_mixed_match_scenario():
    """Bug Condition 1.1 + 1.2: mixed scenario with some matches and some mismatches.

    DOM has:
      - "運送会社コード" (exact match for MD field "運送会社コード") ✓
      - "業者名" (mismatch for MD field "得意先名") ✗ on unfixed code
      - placeholder "例: 2024-01-01" (mismatch for MD field "日付") ✗ on unfixed code

    Fixed code MUST return 3 FieldBBox objects.

    **Validates: Requirements 1.1, 1.2, 1.4**
    """
    dom_elements = [
        _label_element("運送会社コード", x=100, y=50),
        _label_element("業者名", x=100, y=100),
        _placeholder_element("例: 2024-01-01", x=100, y=150),
    ]
    driver = _make_driver(dom_elements)

    result = driver.find_field_bboxes(
        section_selector=None,
        field_names=["運送会社コード", "得意先名", "日付"],
        confidence_threshold=0.4,
    )

    # ASSERTION: fixed code must return all 3 fields
    # Unfixed code returns only 1 (only "運送会社コード" matches exactly)
    assert len(result) == 3, (
        f"BUG CONFIRMED: find_field_bboxes() returned {len(result)} matches for "
        f"['運送会社コード', '得意先名', '日付']. Expected 3 matches. "
        f"Unfixed code only matches '運送会社コード' (exact match) and skips "
        f"'得意先名' (terminology mismatch) and '日付' (placeholder-only)."
    )


# ---------------------------------------------------------------------------
# Property-based test: for any set of MD field names that don't appear in DOM,
# find_field_bboxes() on unfixed code returns fewer results than expected.
# The fixed code must return all fields using fallback strategies.
# ---------------------------------------------------------------------------

# Realistic Japanese field name fragments used in the app
_JP_FIELD_NAMES = [
    "得意先名", "業者名", "運送会社コード", "日付", "区分",
    "ドライバーCD", "ドライバー名", "出社時間", "退社時間",
    "電話番号", "住所", "郵便番号", "担当者", "備考",
]

# DOM labels that are DIFFERENT from the MD field names above
_DOM_LABELS_DIFFERENT = [
    "業者名称", "取引先名", "コード番号", "処理日", "種別",
    "社員番号", "氏名", "標準出社時間", "標準退社時間",
    "連絡先", "所在地", "〒番号", "担当者名", "メモ",
]


@given(
    # Pick 2-4 MD field names that won't match DOM labels
    md_fields=st.lists(
        st.sampled_from(_JP_FIELD_NAMES),
        min_size=2,
        max_size=4,
        unique=True,
    ),
    # Pick 2-4 DOM labels that are different from MD field names
    dom_labels=st.lists(
        st.sampled_from(_DOM_LABELS_DIFFERENT),
        min_size=2,
        max_size=4,
        unique=True,
    ),
)
@settings(
    max_examples=5,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
    deadline=None,
)
def test_property_field_mismatch_returns_all_fields(md_fields, dom_labels):
    """Property 1: Bug Condition — mismatched MD fields must all be matched by fixed code.

    For any set of MD field names that don't appear verbatim in DOM labels,
    the fixed find_field_bboxes() MUST return a result for every field
    (using exact match, fuzzy match, or field order fallback).

    On unfixed code, this test FAILS because unmatched fields are simply skipped.

    **Validates: Requirements 1.1, 1.2, 1.3, 1.4**
    """
    # Build DOM elements from the different labels
    dom_elements = [
        _label_element(label, x=100, y=50 + i * 50)
        for i, label in enumerate(dom_labels)
    ]
    driver = _make_driver(dom_elements)

    result = driver.find_field_bboxes(
        section_selector=None,
        field_names=md_fields,
        confidence_threshold=0.4,
    )

    # ASSERTION: fixed code must return at least min(md_fields, dom_labels) matches
    # The fallback ensures we use all available DOM elements.
    # Fuzzy matching may also contribute additional matches.
    # Unfixed code skips fields that don't meet the fuzzy threshold → len(result) < expected
    expected_min_matches = min(len(md_fields), len(dom_labels))
    assert len(result) >= expected_min_matches, (
        f"BUG CONFIRMED: find_field_bboxes() returned {len(result)} matches "
        f"for {len(md_fields)} MD fields with {len(dom_labels)} DOM elements. "
        f"Expected at least {expected_min_matches} matches. "
        f"MD fields: {md_fields}. "
        f"DOM labels: {dom_labels}. "
        f"The unfixed code skips fields that don't meet the fuzzy threshold. "
        f"Fixed code must use field order fallback to match all available fields."
    )
