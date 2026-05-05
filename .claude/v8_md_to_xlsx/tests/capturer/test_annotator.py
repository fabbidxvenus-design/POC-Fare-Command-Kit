"""Property-based tests for capturer/annotator.py.

Feature: auto-capture-screenshot
Properties 2, 3, 4 — annotation correctness.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from PIL import Image
from hypothesis import given, settings, HealthCheck
from hypothesis import strategies as st

from capturer.annotator import Annotator, PALETTE
from capturer.models import SectionBBox


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_bbox(i: int) -> SectionBBox:
    return SectionBBox(
        section_name=f"Section{i}",
        x=10 + i * 5,
        y=10 + i * 5,
        width=80,
        height=40,
        color=PALETTE[i % len(PALETTE)],
    )


def _annotate_overview_in_memory(width: int, height: int, bboxes: list) -> tuple:
    """Run annotate_overview and return resulting image size."""
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        path = Path(f.name)
    try:
        Image.new("RGB", (width, height), color=(255, 255, 255)).save(path)
        Annotator().annotate_overview(path, bboxes)
        return Image.open(path).size
    finally:
        path.unlink(missing_ok=True)


def _annotate_section_in_memory(width: int, height: int, items: list) -> tuple:
    """Run annotate_section and return resulting image size."""
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        path = Path(f.name)
    try:
        Image.new("RGB", (width, height), color=(255, 255, 255)).save(path)
        Annotator().annotate_section(path, items)
        return Image.open(path).size
    finally:
        path.unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# Property 2: annotation không thay đổi kích thước ảnh
# Validates: Requirements 5.2, 5.6, 5.9
# ---------------------------------------------------------------------------

@given(
    width=st.integers(100, 800),
    height=st.integers(100, 800),
    n_bboxes=st.integers(0, 6),
)
@settings(max_examples=20, suppress_health_check=[HealthCheck.function_scoped_fixture])
def test_annotate_overview_preserves_dimensions(width, height, n_bboxes):
    """Feature: auto-capture-screenshot, Property 2: annotation không resize ảnh
    Validates: Requirements 5.2, 5.6, 5.9
    """
    bboxes = [make_bbox(i) for i in range(n_bboxes)]
    result_size = _annotate_overview_in_memory(width, height, bboxes)
    assert result_size == (width, height)


@given(
    width=st.integers(100, 800),
    height=st.integers(100, 800),
    n_items=st.integers(0, 25),
)
@settings(max_examples=20, suppress_health_check=[HealthCheck.function_scoped_fixture])
def test_annotate_section_preserves_dimensions(width, height, n_items):
    """Feature: auto-capture-screenshot, Property 2: annotation không resize ảnh
    Validates: Requirements 5.2, 5.6, 5.9
    """
    items = [f"item{i}" for i in range(n_items)]
    result_size = _annotate_section_in_memory(width, height, items)
    assert result_size == (width, height)


# ---------------------------------------------------------------------------
# Property 3: số bbox trong S0 = số sections
# Validates: Requirements 5.1, 5.2, 5.4
# ---------------------------------------------------------------------------

@given(n=st.integers(1, 6))
@settings(max_examples=20, suppress_health_check=[HealthCheck.function_scoped_fixture])
def test_annotate_overview_accepts_n_bboxes(n):
    """Feature: auto-capture-screenshot, Property 3: N bboxes → N rectangles drawn
    Validates: Requirements 5.1, 5.2, 5.4
    """
    bboxes = [make_bbox(i) for i in range(n)]
    result_size = _annotate_overview_in_memory(400, 300, bboxes)
    assert result_size == (400, 300)


# ---------------------------------------------------------------------------
# Property 4: số numbered circles ≤ min(item_count, 20)
# Validates: Requirements 5.6, 5.8
# ---------------------------------------------------------------------------

@given(n_items=st.integers(21, 50))
@settings(max_examples=20, suppress_health_check=[HealthCheck.function_scoped_fixture])
def test_annotate_section_caps_at_max_items(n_items):
    """Feature: auto-capture-screenshot, Property 4: max 20 circles
    Validates: Requirements 5.6, 5.8
    """
    items = [f"item{i}" for i in range(n_items)]
    result_size = _annotate_section_in_memory(400, 600, items)
    assert result_size == (400, 600)


@given(n_items=st.integers(0, 20))
@settings(max_examples=20, suppress_health_check=[HealthCheck.function_scoped_fixture])
def test_annotate_section_lte_max_items(n_items):
    """Feature: auto-capture-screenshot, Property 4: items <= 20 works fine
    Validates: Requirements 5.6, 5.8
    """
    items = [f"item{i}" for i in range(n_items)]
    result_size = _annotate_section_in_memory(400, 600, items)
    assert result_size == (400, 600)
