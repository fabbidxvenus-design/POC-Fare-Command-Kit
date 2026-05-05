"""Annotation Matching Algorithm for MD-POC Synchronization.

This module implements the annotation matching algorithm that compares
POC annotations (ground truth) with MD annotations to identify discrepancies.

**Validates: Requirements 2.1, 2.2, 2.3**

The matching algorithm:
1. Matches POC annotations to MD annotations by element name (fuzzy matching for Japanese text)
2. Identifies mismatches: POC annotation number ≠ MD annotation number for same element
3. Identifies missing annotations: POC has annotation but MD does not
4. Identifies extra annotations: MD has annotation but POC does not
5. Handles edge cases: element name variations, partial matches, ambiguous matches
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional, Set, Tuple

from ..capturer.poc_annotation_extractor import POCAnnotation, POCAnnotationMetadata
from ..parser.md_annotation_parser import MDAnnotation, MDAnnotationMetadata


class MatchType(Enum):
    """Type of annotation match."""
    EXACT = "exact"  # Annotations match exactly (same number, same element)
    MISMATCH = "mismatch"  # Same element, different annotation number
    MISSING_IN_MD = "missing_in_md"  # POC has annotation, MD does not
    EXTRA_IN_MD = "extra_in_md"  # MD has annotation, POC does not
    AMBIGUOUS = "ambiguous"  # Multiple possible matches


@dataclass
class AnnotationMatch:
    """Represents a match (or mismatch) between POC and MD annotations.
    
    Attributes:
        match_type: Type of match (exact, mismatch, missing, extra, ambiguous)
        poc_annotation: POC annotation (None if extra_in_md)
        md_annotation: MD annotation (None if missing_in_md)
        confidence: Match confidence score (0.0 to 1.0)
        notes: Additional notes about the match
    """
    match_type: MatchType
    poc_annotation: Optional[POCAnnotation]
    md_annotation: Optional[MDAnnotation]
    confidence: float
    notes: str = ""
    
    def __repr__(self) -> str:
        poc_str = f"POC({self.poc_annotation.number}:{self.poc_annotation.element_name})" if self.poc_annotation else "POC(None)"
        md_str = f"MD({self.md_annotation.number}:{self.md_annotation.element_name})" if self.md_annotation else "MD(None)"
        return f"AnnotationMatch({self.match_type.value}, {poc_str}, {md_str}, confidence={self.confidence:.2f})"


@dataclass
class MatchingResult:
    """Complete result of annotation matching for a section.
    
    Attributes:
        section_id: Section identifier (e.g., "1.4.1")
        matches: List of all annotation matches
        exact_matches: Count of exact matches
        mismatches: Count of mismatches (same element, different number)
        missing_in_md: Count of annotations missing in MD
        extra_in_md: Count of extra annotations in MD
        ambiguous_matches: Count of ambiguous matches
        is_synchronized: True if all annotations match exactly
    """
    section_id: str
    matches: List[AnnotationMatch]
    exact_matches: int
    mismatches: int
    missing_in_md: int
    extra_in_md: int
    ambiguous_matches: int
    is_synchronized: bool
    
    def __repr__(self) -> str:
        return (
            f"MatchingResult(section={self.section_id}, "
            f"exact={self.exact_matches}, mismatch={self.mismatches}, "
            f"missing={self.missing_in_md}, extra={self.extra_in_md}, "
            f"ambiguous={self.ambiguous_matches}, synchronized={self.is_synchronized})"
        )


class TextNormalizer:
    """Normalize Japanese text for fuzzy matching.
    
    Handles common variations in Japanese text:
    - Full-width vs half-width characters
    - Whitespace variations
    - Katakana vs Hiragana
    - Case variations (for romaji)
    """
    
    @staticmethod
    def normalize(text: str) -> str:
        """Normalize text for comparison.
        
        Args:
            text: Input text
        
        Returns:
            Normalized text
        
        Examples:
            >>> normalize("業者ＣＤ")
            "業者cd"
            >>> normalize("ドライバー　名")
            "ドライバー名"
            >>> normalize("ＡＢＣＤ")
            "abcd"
        """
        if not text:
            return ""
        
        # Convert to NFKC normalization (full-width → half-width)
        normalized = unicodedata.normalize('NFKC', text)
        
        # Remove all whitespace
        normalized = re.sub(r'\s+', '', normalized)
        
        # Convert to lowercase (for ASCII characters)
        normalized = normalized.lower()
        
        return normalized
    
    @staticmethod
    def similarity(text1: str, text2: str) -> float:
        """Calculate similarity between two texts.
        
        Uses normalized Levenshtein distance for fuzzy matching.
        
        Args:
            text1: First text
            text2: Second text
        
        Returns:
            Similarity score (0.0 to 1.0), where 1.0 is exact match
        """
        norm1 = TextNormalizer.normalize(text1)
        norm2 = TextNormalizer.normalize(text2)
        
        if norm1 == norm2:
            return 1.0
        
        if not norm1 or not norm2:
            return 0.0
        
        # Calculate Levenshtein distance
        distance = TextNormalizer._levenshtein_distance(norm1, norm2)
        
        # Normalize to similarity score (0.0 to 1.0)
        max_len = max(len(norm1), len(norm2))
        similarity = 1.0 - (distance / max_len)
        
        return similarity
    
    @staticmethod
    def _levenshtein_distance(s1: str, s2: str) -> int:
        """Calculate Levenshtein distance between two strings.
        
        Args:
            s1: First string
            s2: Second string
        
        Returns:
            Edit distance (number of operations to transform s1 to s2)
        """
        if len(s1) < len(s2):
            return TextNormalizer._levenshtein_distance(s2, s1)
        
        if len(s2) == 0:
            return len(s1)
        
        previous_row = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                # Cost of insertions, deletions, or substitutions
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row
        
        return previous_row[-1]


class AnnotationMatcher:
    """Main class for matching POC and MD annotations.
    
    This class implements the annotation matching algorithm described in the design:
    - Match by element name using fuzzy matching
    - Identify mismatches, missing annotations, and extra annotations
    - Handle edge cases (name variations, partial matches, ambiguous matches)
    """
    
    # Similarity threshold for fuzzy matching (0.0 to 1.0)
    # Elements with similarity >= threshold are considered matches
    SIMILARITY_THRESHOLD = 0.85
    
    # Ambiguity threshold - if multiple matches have similar scores within this range,
    # the match is considered ambiguous
    AMBIGUITY_THRESHOLD = 0.05
    
    def __init__(
        self,
        similarity_threshold: float = SIMILARITY_THRESHOLD,
        ambiguity_threshold: float = AMBIGUITY_THRESHOLD
    ):
        """Initialize the annotation matcher.
        
        Args:
            similarity_threshold: Minimum similarity score for matching (0.0 to 1.0)
            ambiguity_threshold: Threshold for detecting ambiguous matches
        """
        self.similarity_threshold = similarity_threshold
        self.ambiguity_threshold = ambiguity_threshold
        self.normalizer = TextNormalizer()
    
    def match_annotations(
        self,
        poc_metadata: POCAnnotationMetadata,
        md_metadata: MDAnnotationMetadata
    ) -> MatchingResult:
        """Match POC annotations with MD annotations for a section.
        
        Args:
            poc_metadata: POC annotation metadata (ground truth)
            md_metadata: MD annotation metadata
        
        Returns:
            MatchingResult containing all matches and statistics
        """
        matches: List[AnnotationMatch] = []
        matched_md_indices: Set[int] = set()
        
        # Phase 1: Match each POC annotation to MD annotations
        for poc_ann in poc_metadata.annotations:
            match = self._find_best_match(poc_ann, md_metadata.annotations, matched_md_indices)
            matches.append(match)
            
            # Mark MD annotation as matched if found
            if match.md_annotation:
                for i, md_ann in enumerate(md_metadata.annotations):
                    if md_ann == match.md_annotation:
                        matched_md_indices.add(i)
                        break
        
        # Phase 2: Identify extra annotations in MD (not matched to any POC annotation)
        for i, md_ann in enumerate(md_metadata.annotations):
            if i not in matched_md_indices:
                extra_match = AnnotationMatch(
                    match_type=MatchType.EXTRA_IN_MD,
                    poc_annotation=None,
                    md_annotation=md_ann,
                    confidence=1.0,
                    notes=f"MD has annotation {md_ann.number} for '{md_ann.element_name}' but POC does not"
                )
                matches.append(extra_match)
        
        # Calculate statistics
        exact_matches = sum(1 for m in matches if m.match_type == MatchType.EXACT)
        mismatches = sum(1 for m in matches if m.match_type == MatchType.MISMATCH)
        missing_in_md = sum(1 for m in matches if m.match_type == MatchType.MISSING_IN_MD)
        extra_in_md = sum(1 for m in matches if m.match_type == MatchType.EXTRA_IN_MD)
        ambiguous_matches = sum(1 for m in matches if m.match_type == MatchType.AMBIGUOUS)
        
        # Determine if synchronized (all annotations match exactly)
        is_synchronized = (
            len(poc_metadata.annotations) == len(md_metadata.annotations)
            and exact_matches == len(poc_metadata.annotations)
            and mismatches == 0
            and missing_in_md == 0
            and extra_in_md == 0
            and ambiguous_matches == 0
        )
        
        return MatchingResult(
            section_id=poc_metadata.section_id,
            matches=matches,
            exact_matches=exact_matches,
            mismatches=mismatches,
            missing_in_md=missing_in_md,
            extra_in_md=extra_in_md,
            ambiguous_matches=ambiguous_matches,
            is_synchronized=is_synchronized
        )
    
    def _find_best_match(
        self,
        poc_ann: POCAnnotation,
        md_annotations: List[MDAnnotation],
        matched_md_indices: Set[int]
    ) -> AnnotationMatch:
        """Find the best matching MD annotation for a POC annotation.
        
        Args:
            poc_ann: POC annotation to match
            md_annotations: List of MD annotations
            matched_md_indices: Set of already matched MD annotation indices
        
        Returns:
            AnnotationMatch representing the best match (or missing/ambiguous)
        """
        if not md_annotations:
            return AnnotationMatch(
                match_type=MatchType.MISSING_IN_MD,
                poc_annotation=poc_ann,
                md_annotation=None,
                confidence=1.0,
                notes=f"POC has annotation {poc_ann.number} for '{poc_ann.element_name}' but MD does not"
            )
        
        # Calculate similarity scores for all unmatched MD annotations
        candidates: List[Tuple[int, MDAnnotation, float]] = []
        
        for i, md_ann in enumerate(md_annotations):
            if i in matched_md_indices:
                continue  # Skip already matched annotations
            
            similarity = self.normalizer.similarity(poc_ann.element_name, md_ann.element_name)
            
            if similarity >= self.similarity_threshold:
                candidates.append((i, md_ann, similarity))
        
        # No candidates found - annotation is missing in MD
        if not candidates:
            return AnnotationMatch(
                match_type=MatchType.MISSING_IN_MD,
                poc_annotation=poc_ann,
                md_annotation=None,
                confidence=1.0,
                notes=f"POC has annotation {poc_ann.number} for '{poc_ann.element_name}' but no similar element found in MD"
            )
        
        # Sort candidates by similarity (descending)
        candidates.sort(key=lambda x: x[2], reverse=True)
        
        # Check for ambiguous matches (multiple candidates with similar scores)
        best_candidate = candidates[0]
        if len(candidates) > 1:
            second_best = candidates[1]
            if best_candidate[2] - second_best[2] < self.ambiguity_threshold:
                # Ambiguous match - multiple candidates with similar scores
                candidate_names = [c[1].element_name for c in candidates[:3]]
                return AnnotationMatch(
                    match_type=MatchType.AMBIGUOUS,
                    poc_annotation=poc_ann,
                    md_annotation=best_candidate[1],
                    confidence=best_candidate[2],
                    notes=f"Ambiguous match for '{poc_ann.element_name}': multiple candidates {candidate_names}"
                )
        
        # Best match found
        _, best_md_ann, similarity = best_candidate
        
        # Determine match type: exact or mismatch
        if poc_ann.number == best_md_ann.number:
            match_type = MatchType.EXACT
            notes = f"Exact match: annotation {poc_ann.number} for '{poc_ann.element_name}'"
        else:
            match_type = MatchType.MISMATCH
            notes = f"Mismatch: POC annotation {poc_ann.number} vs MD annotation {best_md_ann.number} for '{poc_ann.element_name}'"
        
        return AnnotationMatch(
            match_type=match_type,
            poc_annotation=poc_ann,
            md_annotation=best_md_ann,
            confidence=similarity,
            notes=notes
        )
    
    def match_multiple_sections(
        self,
        poc_metadata_list: List[POCAnnotationMetadata],
        md_metadata_list: List[MDAnnotationMetadata]
    ) -> List[MatchingResult]:
        """Match annotations for multiple sections.
        
        Args:
            poc_metadata_list: List of POC annotation metadata
            md_metadata_list: List of MD annotation metadata
        
        Returns:
            List of MatchingResult objects, one per section
        """
        results: List[MatchingResult] = []
        
        # Create a mapping of section_id to MD metadata for quick lookup
        md_by_section = {md.section_id: md for md in md_metadata_list}
        
        for poc_metadata in poc_metadata_list:
            md_metadata = md_by_section.get(poc_metadata.section_id)
            
            if not md_metadata:
                # Section exists in POC but not in MD - all annotations are missing
                matches = [
                    AnnotationMatch(
                        match_type=MatchType.MISSING_IN_MD,
                        poc_annotation=poc_ann,
                        md_annotation=None,
                        confidence=1.0,
                        notes=f"Section {poc_metadata.section_id} exists in POC but not in MD"
                    )
                    for poc_ann in poc_metadata.annotations
                ]
                
                result = MatchingResult(
                    section_id=poc_metadata.section_id,
                    matches=matches,
                    exact_matches=0,
                    mismatches=0,
                    missing_in_md=len(matches),
                    extra_in_md=0,
                    ambiguous_matches=0,
                    is_synchronized=False
                )
            else:
                # Match annotations for this section
                result = self.match_annotations(poc_metadata, md_metadata)
            
            results.append(result)
        
        return results


# Convenience functions

def match_annotations(
    poc_metadata: POCAnnotationMetadata,
    md_metadata: MDAnnotationMetadata,
    similarity_threshold: float = AnnotationMatcher.SIMILARITY_THRESHOLD
) -> MatchingResult:
    """Match POC and MD annotations for a section.
    
    Convenience function that creates a matcher and performs matching.
    
    Args:
        poc_metadata: POC annotation metadata (ground truth)
        md_metadata: MD annotation metadata
        similarity_threshold: Minimum similarity score for matching
    
    Returns:
        MatchingResult containing all matches and statistics
    """
    matcher = AnnotationMatcher(similarity_threshold=similarity_threshold)
    return matcher.match_annotations(poc_metadata, md_metadata)


def is_synchronized(
    poc_metadata: POCAnnotationMetadata,
    md_metadata: MDAnnotationMetadata
) -> bool:
    """Check if POC and MD annotations are synchronized.
    
    Args:
        poc_metadata: POC annotation metadata (ground truth)
        md_metadata: MD annotation metadata
    
    Returns:
        True if all annotations match exactly, False otherwise
    """
    result = match_annotations(poc_metadata, md_metadata)
    return result.is_synchronized
