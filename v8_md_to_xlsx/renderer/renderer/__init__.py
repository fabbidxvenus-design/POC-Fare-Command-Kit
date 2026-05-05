"""HTML snapshot renderer — converts output.xlsx to HTML for visual review.

Public API:
    render_html(xlsx_path, out_dir) -> list[Path]
"""
from __future__ import annotations

from .html_snapshot import render_html

__all__ = ["render_html"]
