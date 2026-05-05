"""Annotation matching module for MD-POC synchronization.

This module provides functionality to match POC annotations (ground truth)
with MD annotations to identify discrepancies that need to be synchronized.
"""

from .annotation_matcher import (
    AnnotationMatch,
    AnnotationMatcher,
    MatchingResult,
    MatchType,
    TextNormalizer,
    is_synchronized,
    match_annotations,
)

__all__ = [
    "AnnotationMatch",
    "AnnotationMatcher",
    "MatchingResult",
    "MatchType",
    "TextNormalizer",
    "is_synchronized",
    "match_annotations",
]
