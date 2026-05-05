"""MD parser — converts 基本設計_v2.md files into validated Document models.

Public API:
    parse_md(path: Path) -> tuple[Document, list[ParseWarning]]
    parse_md_annotations(path: Path) -> list[MDAnnotationMetadata]
"""
from __future__ import annotations

from .md_annotation_parser import (
    MDAnnotation,
    MDAnnotationMetadata,
    find_annotation_by_element_name,
    get_annotation_count,
    parse_md_annotations,
    parse_md_annotations_by_section,
)
from .md_parser import ParseWarning, parse_md

__all__ = [
    "parse_md",
    "ParseWarning",
    "parse_md_annotations",
    "parse_md_annotations_by_section",
    "get_annotation_count",
    "find_annotation_by_element_name",
    "MDAnnotation",
    "MDAnnotationMetadata",
]
