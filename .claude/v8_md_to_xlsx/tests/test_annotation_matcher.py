"""Unit tests for annotation matching algorithm.

Tests the annotation matching functionality that compares POC annotations
with MD annotations to identify discrepancies.

**Validates: Requirements 2.1, 2.2, 2.3**
"""

import pytest
from pathlib import Path

from v8_md_to_xlsx.capturer.poc_annotation_extractor import POCAnnotation, POCAnnotationMetadata
from v8_md_to_xlsx.parser.md_annotation_parser import MDAnnotation, MDAnnotationMetadata
from v8_md_to_xlsx.matcher.annotation_matcher import (
    AnnotationMatcher,
    MatchType,
    TextNormalizer,
    match_annotations,
    is_synchronized,
)


# ============================================================================
# Test TextNormalizer
# ============================================================================

class TestTextNormalizer:
    """Test text normalization for fuzzy matching."""
    
    def test_normalize_full_width_to_half_width(self):
        """Test conversion of full-width characters to half-width."""
        normalizer = TextNormalizer()
        
        # Full-width ASCII → half-width
        assert normalizer.normalize("ＡＢＣ") == "abc"
        assert normalizer.normalize("１２３") == "123"
        
        # Full-width katakana remains (NFKC doesn't change it)
        # But spaces are removed
        assert normalizer.normalize("カタカナ　テスト") == "カタカナテスト"
    
    def test_normalize_removes_whitespace(self):
        """Test removal of all whitespace."""
        normalizer = TextNormalizer()
        
        assert normalizer.normalize("業者 CD") == "業者cd"
        assert normalizer.normalize("ドライバー　名") == "ドライバー名"
        assert normalizer.normalize("  spaces  ") == "spaces"
    
    def test_normalize_lowercase(self):
        """Test conversion to lowercase."""
        normalizer = TextNormalizer()
        
        assert normalizer.normalize("ABC") == "abc"
        assert normalizer.normalize("業者CD") == "業者cd"
        assert normalizer.normalize("MixedCase") == "mixedcase"
    
    def test_normalize_empty_string(self):
        """Test normalization of empty string."""
        normalizer = TextNormalizer()
        
        assert normalizer.normalize("") == ""
        assert normalizer.normalize("   ") == ""
    
    def test_similarity_exact_match(self):
        """Test similarity calculation for exact matches."""
        normalizer = TextNormalizer()
        
        # Exact match after normalization
        assert normalizer.similarity("業者", "業者") == 1.0
        assert normalizer.similarity("業者CD", "業者ＣＤ") == 1.0
        assert normalizer.similarity("ABC", "abc") == 1.0
    
    def test_similarity_partial_match(self):
        """Test similarity calculation for partial matches."""
        normalizer = TextNormalizer()
        
        # Similar but not identical
        sim1 = normalizer.similarity("業者", "業者名")
        assert 0.5 < sim1 < 1.0
        
        sim2 = normalizer.similarity("ドライバー", "ドライバ")
        assert 0.8 <= sim2 < 1.0
    
    def test_similarity_no_match(self):
        """Test similarity calculation for completely different strings."""
        normalizer = TextNormalizer()
        
        sim = normalizer.similarity("業者", "配送日")
        assert sim < 0.5
    
    def test_similarity_empty_strings(self):
        """Test similarity with empty strings."""
        normalizer = TextNormalizer()
        
        assert normalizer.similarity("", "") == 1.0
        assert normalizer.similarity("業者", "") == 0.0
        assert normalizer.similarity("", "業者") == 0.0


# ============================================================================
# Test AnnotationMatcher - Basic Matching
# ============================================================================

class TestAnnotationMatcherBasic:
    """Test basic annotation matching functionality."""
    
    def test_exact_match(self):
        """Test exact match: same element name, same annotation number."""
        poc_metadata = POCAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            screenshot_path=Path("test.png"),
            annotations=[
                POCAnnotation(number=1, element_name="業者", x=100, y=50),
                POCAnnotation(number=2, element_name="号車", x=200, y=50),
            ]
        )
        
        md_metadata = MDAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            annotations=[
                MDAnnotation(number=1, element_name="業者", section="検索条件エリア"),
                MDAnnotation(number=2, element_name="号車", section="検索条件エリア"),
            ]
        )
        
        result = match_annotations(poc_metadata, md_metadata)
        
        assert result.is_synchronized is True
        assert result.exact_matches == 2
        assert result.mismatches == 0
        assert result.missing_in_md == 0
        assert result.extra_in_md == 0
        assert len(result.matches) == 2
        
        # Check match types
        for match in result.matches:
            assert match.match_type == MatchType.EXACT
            assert match.confidence >= 0.85
    
    def test_mismatch_annotation_numbers(self):
        """Test mismatch: same element name, different annotation number."""
        poc_metadata = POCAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            screenshot_path=Path("test.png"),
            annotations=[
                POCAnnotation(number=2, element_name="業者", x=100, y=50),
                POCAnnotation(number=1, element_name="号車", x=200, y=50),
            ]
        )
        
        md_metadata = MDAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            annotations=[
                MDAnnotation(number=1, element_name="業者", section="検索条件エリア"),
                MDAnnotation(number=2, element_name="号車", section="検索条件エリア"),
            ]
        )
        
        result = match_annotations(poc_metadata, md_metadata)
        
        assert result.is_synchronized is False
        assert result.exact_matches == 0
        assert result.mismatches == 2
        assert result.missing_in_md == 0
        assert result.extra_in_md == 0
        
        # Check match types
        for match in result.matches:
            assert match.match_type == MatchType.MISMATCH
    
    def test_missing_annotation_in_md(self):
        """Test missing annotation: POC has annotation but MD does not."""
        poc_metadata = POCAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            screenshot_path=Path("test.png"),
            annotations=[
                POCAnnotation(number=1, element_name="業者", x=100, y=50),
                POCAnnotation(number=2, element_name="号車", x=200, y=50),
                POCAnnotation(number=3, element_name="ドライバー", x=300, y=50),
            ]
        )
        
        md_metadata = MDAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            annotations=[
                MDAnnotation(number=1, element_name="業者", section="検索条件エリア"),
                MDAnnotation(number=2, element_name="号車", section="検索条件エリア"),
                # Missing: ドライバー
            ]
        )
        
        result = match_annotations(poc_metadata, md_metadata)
        
        assert result.is_synchronized is False
        assert result.exact_matches == 2
        assert result.mismatches == 0
        assert result.missing_in_md == 1
        assert result.extra_in_md == 0
        
        # Find the missing annotation match
        missing_matches = [m for m in result.matches if m.match_type == MatchType.MISSING_IN_MD]
        assert len(missing_matches) == 1
        assert missing_matches[0].poc_annotation.element_name == "ドライバー"
        assert missing_matches[0].md_annotation is None
    
    def test_extra_annotation_in_md(self):
        """Test extra annotation: MD has annotation but POC does not."""
        poc_metadata = POCAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            screenshot_path=Path("test.png"),
            annotations=[
                POCAnnotation(number=1, element_name="業者", x=100, y=50),
                POCAnnotation(number=2, element_name="号車", x=200, y=50),
            ]
        )
        
        md_metadata = MDAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            annotations=[
                MDAnnotation(number=1, element_name="業者", section="検索条件エリア"),
                MDAnnotation(number=2, element_name="号車", section="検索条件エリア"),
                MDAnnotation(number=3, element_name="配送日", section="検索条件エリア"),
            ]
        )
        
        result = match_annotations(poc_metadata, md_metadata)
        
        assert result.is_synchronized is False
        assert result.exact_matches == 2
        assert result.mismatches == 0
        assert result.missing_in_md == 0
        assert result.extra_in_md == 1
        
        # Find the extra annotation match
        extra_matches = [m for m in result.matches if m.match_type == MatchType.EXTRA_IN_MD]
        assert len(extra_matches) == 1
        assert extra_matches[0].md_annotation.element_name == "配送日"
        assert extra_matches[0].poc_annotation is None


# ============================================================================
# Test AnnotationMatcher - Fuzzy Matching
# ============================================================================

class TestAnnotationMatcherFuzzy:
    """Test fuzzy matching for element name variations."""
    
    def test_fuzzy_match_full_width_half_width(self):
        """Test fuzzy matching with full-width vs half-width characters."""
        poc_metadata = POCAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            screenshot_path=Path("test.png"),
            annotations=[
                POCAnnotation(number=1, element_name="業者CD", x=100, y=50),
            ]
        )
        
        md_metadata = MDAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            annotations=[
                MDAnnotation(number=1, element_name="業者ＣＤ", section="検索条件エリア"),
            ]
        )
        
        result = match_annotations(poc_metadata, md_metadata)
        
        assert result.is_synchronized is True
        assert result.exact_matches == 1
        assert result.matches[0].match_type == MatchType.EXACT
    
    def test_fuzzy_match_whitespace_variations(self):
        """Test fuzzy matching with whitespace variations."""
        poc_metadata = POCAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            screenshot_path=Path("test.png"),
            annotations=[
                POCAnnotation(number=1, element_name="ドライバー名", x=100, y=50),
            ]
        )
        
        md_metadata = MDAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            annotations=[
                MDAnnotation(number=1, element_name="ドライバー　名", section="検索条件エリア"),
            ]
        )
        
        result = match_annotations(poc_metadata, md_metadata)
        
        assert result.is_synchronized is True
        assert result.exact_matches == 1
    
    def test_fuzzy_match_case_variations(self):
        """Test fuzzy matching with case variations."""
        poc_metadata = POCAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            screenshot_path=Path("test.png"),
            annotations=[
                POCAnnotation(number=1, element_name="業者cd", x=100, y=50),
            ]
        )
        
        md_metadata = MDAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            annotations=[
                MDAnnotation(number=1, element_name="業者CD", section="検索条件エリア"),
            ]
        )
        
        result = match_annotations(poc_metadata, md_metadata)
        
        assert result.is_synchronized is True
        assert result.exact_matches == 1
    
    def test_partial_match_below_threshold(self):
        """Test that partial matches below threshold are not matched."""
        poc_metadata = POCAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            screenshot_path=Path("test.png"),
            annotations=[
                POCAnnotation(number=1, element_name="業者", x=100, y=50),
            ]
        )
        
        md_metadata = MDAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            annotations=[
                MDAnnotation(number=1, element_name="配送日", section="検索条件エリア"),
            ]
        )
        
        result = match_annotations(poc_metadata, md_metadata)
        
        # Should not match - completely different element names
        assert result.is_synchronized is False
        assert result.missing_in_md == 1
        assert result.extra_in_md == 1


# ============================================================================
# Test AnnotationMatcher - Edge Cases
# ============================================================================

class TestAnnotationMatcherEdgeCases:
    """Test edge cases in annotation matching."""
    
    def test_empty_poc_annotations(self):
        """Test matching with empty POC annotations."""
        poc_metadata = POCAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            screenshot_path=Path("test.png"),
            annotations=[]
        )
        
        md_metadata = MDAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            annotations=[
                MDAnnotation(number=1, element_name="業者", section="検索条件エリア"),
            ]
        )
        
        result = match_annotations(poc_metadata, md_metadata)
        
        assert result.is_synchronized is False
        assert result.exact_matches == 0
        assert result.extra_in_md == 1
    
    def test_empty_md_annotations(self):
        """Test matching with empty MD annotations."""
        poc_metadata = POCAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            screenshot_path=Path("test.png"),
            annotations=[
                POCAnnotation(number=1, element_name="業者", x=100, y=50),
            ]
        )
        
        md_metadata = MDAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            annotations=[]
        )
        
        result = match_annotations(poc_metadata, md_metadata)
        
        assert result.is_synchronized is False
        assert result.exact_matches == 0
        assert result.missing_in_md == 1
    
    def test_both_empty(self):
        """Test matching with both POC and MD annotations empty."""
        poc_metadata = POCAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            screenshot_path=Path("test.png"),
            annotations=[]
        )
        
        md_metadata = MDAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            annotations=[]
        )
        
        result = match_annotations(poc_metadata, md_metadata)
        
        # Both empty = synchronized
        assert result.is_synchronized is True
        assert result.exact_matches == 0
        assert len(result.matches) == 0
    
    def test_ambiguous_match(self):
        """Test detection of ambiguous matches."""
        # Create a scenario where multiple MD annotations have similar names
        poc_metadata = POCAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            screenshot_path=Path("test.png"),
            annotations=[
                POCAnnotation(number=1, element_name="業者", x=100, y=50),
            ]
        )
        
        md_metadata = MDAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            annotations=[
                MDAnnotation(number=1, element_name="業者", section="検索条件エリア"),
                MDAnnotation(number=2, element_name="業者名", section="検索条件エリア"),
            ]
        )
        
        # With default threshold, "業者" should match "業者" exactly
        # and "業者名" should be extra
        result = match_annotations(poc_metadata, md_metadata)
        
        # Should match "業者" exactly
        assert result.exact_matches == 1
        assert result.extra_in_md == 1
    
    def test_multiple_sections(self):
        """Test matching multiple sections."""
        matcher = AnnotationMatcher()
        
        poc_list = [
            POCAnnotationMetadata(
                section_id="1.4.1",
                section_name="検索条件エリア",
                screenshot_path=Path("s1-141.png"),
                annotations=[
                    POCAnnotation(number=1, element_name="業者", x=100, y=50),
                ]
            ),
            POCAnnotationMetadata(
                section_id="1.4.2",
                section_name="一覧グリッド",
                screenshot_path=Path("s2-142.png"),
                annotations=[
                    POCAnnotation(number=1, element_name="配送日", x=100, y=50),
                ]
            ),
        ]
        
        md_list = [
            MDAnnotationMetadata(
                section_id="1.4.1",
                section_name="検索条件エリア",
                annotations=[
                    MDAnnotation(number=1, element_name="業者", section="検索条件エリア"),
                ]
            ),
            MDAnnotationMetadata(
                section_id="1.4.2",
                section_name="一覧グリッド",
                annotations=[
                    MDAnnotation(number=1, element_name="配送日", section="一覧グリッド"),
                ]
            ),
        ]
        
        results = matcher.match_multiple_sections(poc_list, md_list)
        
        assert len(results) == 2
        assert all(r.is_synchronized for r in results)


# ============================================================================
# Test Convenience Functions
# ============================================================================

class TestConvenienceFunctions:
    """Test convenience functions."""
    
    def test_is_synchronized_true(self):
        """Test is_synchronized returns True for synchronized annotations."""
        poc_metadata = POCAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            screenshot_path=Path("test.png"),
            annotations=[
                POCAnnotation(number=1, element_name="業者", x=100, y=50),
            ]
        )
        
        md_metadata = MDAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            annotations=[
                MDAnnotation(number=1, element_name="業者", section="検索条件エリア"),
            ]
        )
        
        assert is_synchronized(poc_metadata, md_metadata) is True
    
    def test_is_synchronized_false(self):
        """Test is_synchronized returns False for mismatched annotations."""
        poc_metadata = POCAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            screenshot_path=Path("test.png"),
            annotations=[
                POCAnnotation(number=2, element_name="業者", x=100, y=50),
            ]
        )
        
        md_metadata = MDAnnotationMetadata(
            section_id="1.4.1",
            section_name="検索条件エリア",
            annotations=[
                MDAnnotation(number=1, element_name="業者", section="検索条件エリア"),
            ]
        )
        
        assert is_synchronized(poc_metadata, md_metadata) is False
