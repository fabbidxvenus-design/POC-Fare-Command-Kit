"""Example usage of the annotation matcher module.

This script demonstrates how to use the annotation matching algorithm
to compare POC annotations with MD annotations.
"""

from pathlib import Path

from v8_md_to_xlsx.capturer.poc_annotation_extractor import POCAnnotation, POCAnnotationMetadata
from v8_md_to_xlsx.parser.md_annotation_parser import MDAnnotation, MDAnnotationMetadata
from v8_md_to_xlsx.matcher import (
    AnnotationMatcher,
    MatchType,
    match_annotations,
    is_synchronized,
)


def example_exact_match():
    """Example: Annotations match exactly (synchronized)."""
    print("=" * 80)
    print("Example 1: Exact Match (Synchronized)")
    print("=" * 80)
    
    # POC annotations (ground truth from screenshot)
    poc_metadata = POCAnnotationMetadata(
        section_id="1.4.1",
        section_name="検索条件エリア",
        screenshot_path=Path("s1-141-search-area.png"),
        annotations=[
            POCAnnotation(number=1, element_name="業者", x=100, y=50),
            POCAnnotation(number=2, element_name="号車", x=200, y=50),
            POCAnnotation(number=3, element_name="ドライバー", x=300, y=50),
        ]
    )
    
    # MD annotations (from design spec file)
    md_metadata = MDAnnotationMetadata(
        section_id="1.4.1",
        section_name="検索条件エリア",
        annotations=[
            MDAnnotation(number=1, element_name="業者", section="検索条件エリア"),
            MDAnnotation(number=2, element_name="号車", section="検索条件エリア"),
            MDAnnotation(number=3, element_name="ドライバー", section="検索条件エリア"),
        ]
    )
    
    # Match annotations
    result = match_annotations(poc_metadata, md_metadata)
    
    print(f"Section: {result.section_id}")
    print(f"Synchronized: {result.is_synchronized}")
    print(f"Exact matches: {result.exact_matches}")
    print(f"Mismatches: {result.mismatches}")
    print(f"Missing in MD: {result.missing_in_md}")
    print(f"Extra in MD: {result.extra_in_md}")
    print()


def example_mismatch():
    """Example: Annotation numbers don't match (needs synchronization)."""
    print("=" * 80)
    print("Example 2: Annotation Number Mismatch")
    print("=" * 80)
    
    # POC annotations (ground truth)
    poc_metadata = POCAnnotationMetadata(
        section_id="1.4.1",
        section_name="検索条件エリア",
        screenshot_path=Path("s1-141-search-area.png"),
        annotations=[
            POCAnnotation(number=2, element_name="業者", x=100, y=50),  # POC shows 2
            POCAnnotation(number=1, element_name="号車", x=200, y=50),  # POC shows 1
            POCAnnotation(number=3, element_name="ドライバー", x=300, y=50),
        ]
    )
    
    # MD annotations (incorrect numbering)
    md_metadata = MDAnnotationMetadata(
        section_id="1.4.1",
        section_name="検索条件エリア",
        annotations=[
            MDAnnotation(number=1, element_name="業者", section="検索条件エリア"),  # MD has 1
            MDAnnotation(number=2, element_name="号車", section="検索条件エリア"),  # MD has 2
            MDAnnotation(number=3, element_name="ドライバー", section="検索条件エリア"),
        ]
    )
    
    # Match annotations
    result = match_annotations(poc_metadata, md_metadata)
    
    print(f"Section: {result.section_id}")
    print(f"Synchronized: {result.is_synchronized}")
    print(f"Exact matches: {result.exact_matches}")
    print(f"Mismatches: {result.mismatches}")
    print()
    
    # Show detailed mismatch information
    print("Mismatch details:")
    for match in result.matches:
        if match.match_type == MatchType.MISMATCH:
            print(f"  Element: {match.poc_annotation.element_name}")
            print(f"    POC annotation: {match.poc_annotation.number}")
            print(f"    MD annotation: {match.md_annotation.number}")
            print(f"    → MD needs to be updated to {match.poc_annotation.number}")
    print()


def example_missing_annotation():
    """Example: POC has annotation but MD doesn't (needs addition)."""
    print("=" * 80)
    print("Example 3: Missing Annotation in MD")
    print("=" * 80)
    
    # POC annotations (ground truth)
    poc_metadata = POCAnnotationMetadata(
        section_id="1.4.1",
        section_name="検索条件エリア",
        screenshot_path=Path("s1-141-search-area.png"),
        annotations=[
            POCAnnotation(number=1, element_name="業者", x=100, y=50),
            POCAnnotation(number=2, element_name="号車", x=200, y=50),
            POCAnnotation(number=3, element_name="ドライバー", x=300, y=50),
            POCAnnotation(number=4, element_name="配送日", x=400, y=50),  # Missing in MD
        ]
    )
    
    # MD annotations (missing one annotation)
    md_metadata = MDAnnotationMetadata(
        section_id="1.4.1",
        section_name="検索条件エリア",
        annotations=[
            MDAnnotation(number=1, element_name="業者", section="検索条件エリア"),
            MDAnnotation(number=2, element_name="号車", section="検索条件エリア"),
            MDAnnotation(number=3, element_name="ドライバー", section="検索条件エリア"),
            # Missing: 配送日
        ]
    )
    
    # Match annotations
    result = match_annotations(poc_metadata, md_metadata)
    
    print(f"Section: {result.section_id}")
    print(f"Synchronized: {result.is_synchronized}")
    print(f"Missing in MD: {result.missing_in_md}")
    print()
    
    # Show missing annotations
    print("Missing annotations:")
    for match in result.matches:
        if match.match_type == MatchType.MISSING_IN_MD:
            print(f"  Element: {match.poc_annotation.element_name}")
            print(f"    POC annotation: {match.poc_annotation.number}")
            print(f"    → Needs to be added to MD")
    print()


def example_extra_annotation():
    """Example: MD has annotation but POC doesn't (needs removal)."""
    print("=" * 80)
    print("Example 4: Extra Annotation in MD")
    print("=" * 80)
    
    # POC annotations (ground truth)
    poc_metadata = POCAnnotationMetadata(
        section_id="1.4.1",
        section_name="検索条件エリア",
        screenshot_path=Path("s1-141-search-area.png"),
        annotations=[
            POCAnnotation(number=1, element_name="業者", x=100, y=50),
            POCAnnotation(number=2, element_name="号車", x=200, y=50),
        ]
    )
    
    # MD annotations (has extra annotation)
    md_metadata = MDAnnotationMetadata(
        section_id="1.4.1",
        section_name="検索条件エリア",
        annotations=[
            MDAnnotation(number=1, element_name="業者", section="検索条件エリア"),
            MDAnnotation(number=2, element_name="号車", section="検索条件エリア"),
            MDAnnotation(number=3, element_name="配送日", section="検索条件エリア"),  # Extra
        ]
    )
    
    # Match annotations
    result = match_annotations(poc_metadata, md_metadata)
    
    print(f"Section: {result.section_id}")
    print(f"Synchronized: {result.is_synchronized}")
    print(f"Extra in MD: {result.extra_in_md}")
    print()
    
    # Show extra annotations
    print("Extra annotations:")
    for match in result.matches:
        if match.match_type == MatchType.EXTRA_IN_MD:
            print(f"  Element: {match.md_annotation.element_name}")
            print(f"    MD annotation: {match.md_annotation.number}")
            print(f"    → Should be removed from MD (not in POC)")
    print()


def example_fuzzy_matching():
    """Example: Fuzzy matching handles text variations."""
    print("=" * 80)
    print("Example 5: Fuzzy Matching (Text Variations)")
    print("=" * 80)
    
    # POC annotations (ground truth)
    poc_metadata = POCAnnotationMetadata(
        section_id="1.4.1",
        section_name="検索条件エリア",
        screenshot_path=Path("s1-141-search-area.png"),
        annotations=[
            POCAnnotation(number=1, element_name="業者CD", x=100, y=50),  # Half-width
            POCAnnotation(number=2, element_name="ドライバー名", x=200, y=50),  # No space
        ]
    )
    
    # MD annotations (with text variations)
    md_metadata = MDAnnotationMetadata(
        section_id="1.4.1",
        section_name="検索条件エリア",
        annotations=[
            MDAnnotation(number=1, element_name="業者ＣＤ", section="検索条件エリア"),  # Full-width
            MDAnnotation(number=2, element_name="ドライバー　名", section="検索条件エリア"),  # With space
        ]
    )
    
    # Match annotations
    result = match_annotations(poc_metadata, md_metadata)
    
    print(f"Section: {result.section_id}")
    print(f"Synchronized: {result.is_synchronized}")
    print(f"Exact matches: {result.exact_matches}")
    print()
    
    print("Fuzzy matching successfully handled:")
    print("  - Full-width vs half-width: 業者CD ≈ 業者ＣＤ")
    print("  - Whitespace variations: ドライバー名 ≈ ドライバー　名")
    print()


def example_batch_processing():
    """Example: Process multiple sections at once."""
    print("=" * 80)
    print("Example 6: Batch Processing Multiple Sections")
    print("=" * 80)
    
    # POC annotations for multiple sections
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
        POCAnnotationMetadata(
            section_id="1.4.3",
            section_name="編集フォーム",
            screenshot_path=Path("s3-143.png"),
            annotations=[
                POCAnnotation(number=1, element_name="荷主名", x=100, y=50),
            ]
        ),
    ]
    
    # MD annotations for multiple sections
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
                MDAnnotation(number=2, element_name="配送日", section="一覧グリッド"),  # Mismatch
            ]
        ),
        MDAnnotationMetadata(
            section_id="1.4.3",
            section_name="編集フォーム",
            annotations=[
                MDAnnotation(number=1, element_name="荷主名", section="編集フォーム"),
            ]
        ),
    ]
    
    # Batch process
    matcher = AnnotationMatcher()
    results = matcher.match_multiple_sections(poc_list, md_list)
    
    print(f"Processed {len(results)} sections:")
    for result in results:
        status = "✓ Synchronized" if result.is_synchronized else "✗ Needs sync"
        print(f"  Section {result.section_id}: {status}")
        if not result.is_synchronized:
            print(f"    Mismatches: {result.mismatches}, Missing: {result.missing_in_md}, Extra: {result.extra_in_md}")
    print()


def main():
    """Run all examples."""
    example_exact_match()
    example_mismatch()
    example_missing_annotation()
    example_extra_annotation()
    example_fuzzy_matching()
    example_batch_processing()
    
    print("=" * 80)
    print("All examples completed!")
    print("=" * 80)


if __name__ == "__main__":
    main()
