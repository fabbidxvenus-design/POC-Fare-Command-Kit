# Annotation Matcher Module

This module implements the annotation matching algorithm for the MD-POC annotation synchronization bugfix.

## Overview

The annotation matcher compares POC annotations (ground truth from screenshots) with MD annotations (from design specification files) to identify discrepancies that need to be synchronized.

**Validates: Requirements 2.1, 2.2, 2.3**

## Features

### 1. Fuzzy Matching

The matcher uses fuzzy text matching to handle common variations in Japanese element names:

- **Full-width vs half-width characters**: `業者CD` matches `業者ＣＤ`
- **Whitespace variations**: `ドライバー名` matches `ドライバー　名`
- **Case variations**: `業者cd` matches `業者CD`
- **Partial matches**: Uses Levenshtein distance for similarity scoring

### 2. Match Types

The matcher identifies five types of annotation relationships:

- **EXACT**: Same element name, same annotation number (synchronized)
- **MISMATCH**: Same element name, different annotation number (needs sync)
- **MISSING_IN_MD**: POC has annotation but MD does not (needs addition)
- **EXTRA_IN_MD**: MD has annotation but POC does not (needs removal)
- **AMBIGUOUS**: Multiple possible matches with similar scores (needs manual review)

### 3. Edge Case Handling

- Empty annotation lists (POC or MD)
- Element name variations (normalization)
- Ambiguous matches (multiple candidates with similar scores)
- Multiple sections (batch processing)

## Usage

### Basic Usage

```python
from pathlib import Path
from v8_md_to_xlsx.capturer.poc_annotation_extractor import POCAnnotation, POCAnnotationMetadata
from v8_md_to_xlsx.parser.md_annotation_parser import MDAnnotation, MDAnnotationMetadata
from v8_md_to_xlsx.matcher import match_annotations, is_synchronized

# Create POC metadata (from screenshot extraction)
poc_metadata = POCAnnotationMetadata(
    section_id="1.4.1",
    section_name="検索条件エリア",
    screenshot_path=Path("s1-141-search-area.png"),
    annotations=[
        POCAnnotation(number=1, element_name="業者", x=100, y=50),
        POCAnnotation(number=2, element_name="号車", x=200, y=50),
    ]
)

# Create MD metadata (from MD file parsing)
md_metadata = MDAnnotationMetadata(
    section_id="1.4.1",
    section_name="検索条件エリア",
    annotations=[
        MDAnnotation(number=1, element_name="業者", section="検索条件エリア"),
        MDAnnotation(number=2, element_name="号車", section="検索条件エリア"),
    ]
)

# Match annotations
result = match_annotations(poc_metadata, md_metadata)

# Check if synchronized
if result.is_synchronized:
    print("Annotations are synchronized!")
else:
    print(f"Found {result.mismatches} mismatches")
    print(f"Missing in MD: {result.missing_in_md}")
    print(f"Extra in MD: {result.extra_in_md}")
```

### Quick Synchronization Check

```python
from v8_md_to_xlsx.matcher import is_synchronized

# Quick check without detailed results
if is_synchronized(poc_metadata, md_metadata):
    print("Synchronized!")
else:
    print("Needs synchronization")
```

### Detailed Match Analysis

```python
from v8_md_to_xlsx.matcher import match_annotations, MatchType

result = match_annotations(poc_metadata, md_metadata)

# Analyze each match
for match in result.matches:
    if match.match_type == MatchType.MISMATCH:
        print(f"Mismatch: {match.poc_annotation.element_name}")
        print(f"  POC annotation: {match.poc_annotation.number}")
        print(f"  MD annotation: {match.md_annotation.number}")
        print(f"  Confidence: {match.confidence:.2f}")
    
    elif match.match_type == MatchType.MISSING_IN_MD:
        print(f"Missing in MD: {match.poc_annotation.element_name}")
        print(f"  POC annotation: {match.poc_annotation.number}")
    
    elif match.match_type == MatchType.EXTRA_IN_MD:
        print(f"Extra in MD: {match.md_annotation.element_name}")
        print(f"  MD annotation: {match.md_annotation.number}")
```

### Batch Processing Multiple Sections

```python
from v8_md_to_xlsx.matcher import AnnotationMatcher

matcher = AnnotationMatcher()

# Match multiple sections at once
results = matcher.match_multiple_sections(poc_metadata_list, md_metadata_list)

# Analyze results
for result in results:
    print(f"Section {result.section_id}: {result}")
    if not result.is_synchronized:
        print(f"  Needs synchronization")
```

### Custom Similarity Threshold

```python
from v8_md_to_xlsx.matcher import AnnotationMatcher

# Use a stricter similarity threshold (default is 0.85)
matcher = AnnotationMatcher(similarity_threshold=0.90)

result = matcher.match_annotations(poc_metadata, md_metadata)
```

## Algorithm Details

### Text Normalization

The `TextNormalizer` class normalizes Japanese text for comparison:

1. **NFKC Normalization**: Converts full-width characters to half-width
2. **Whitespace Removal**: Removes all whitespace characters
3. **Lowercase Conversion**: Converts ASCII characters to lowercase

Example:
```
"業者　ＣＤ" → "業者cd"
```

### Similarity Calculation

Uses normalized Levenshtein distance:

```
similarity = 1.0 - (edit_distance / max_length)
```

- Similarity of 1.0 = exact match
- Similarity >= 0.85 (default threshold) = considered a match
- Similarity < 0.85 = not a match

### Matching Process

1. **Phase 1**: For each POC annotation, find the best matching MD annotation
   - Calculate similarity scores for all unmatched MD annotations
   - Select the best match above the similarity threshold
   - Detect ambiguous matches (multiple candidates with similar scores)
   - Determine match type (EXACT, MISMATCH, MISSING_IN_MD, AMBIGUOUS)

2. **Phase 2**: Identify extra annotations in MD
   - Any MD annotation not matched in Phase 1 is marked as EXTRA_IN_MD

3. **Phase 3**: Calculate statistics and determine synchronization status

## Configuration

### Similarity Threshold

Default: `0.85` (85% similarity required for matching)

Adjust this value based on your needs:
- Higher threshold (0.90-0.95): Stricter matching, fewer false positives
- Lower threshold (0.75-0.85): More lenient matching, may catch more variations

### Ambiguity Threshold

Default: `0.05` (5% difference between top candidates)

If the top two match candidates have similarity scores within this threshold, the match is considered ambiguous and requires manual review.

## Testing

The module includes comprehensive unit tests covering:

- Text normalization (full-width, whitespace, case)
- Exact matches
- Mismatches (same element, different number)
- Missing annotations (POC has, MD doesn't)
- Extra annotations (MD has, POC doesn't)
- Fuzzy matching (name variations)
- Edge cases (empty lists, ambiguous matches)
- Batch processing (multiple sections)

Run tests:
```bash
pytest v8_md_to_xlsx/tests/test_annotation_matcher.py -v
```

## Integration

This module is part of the MD-POC annotation synchronization workflow:

1. **POC Annotation Extraction** (`poc_annotation_extractor.py`) - Extract annotations from POC screenshots
2. **MD Annotation Parsing** (`md_annotation_parser.py`) - Parse annotations from MD files
3. **Annotation Matching** (`annotation_matcher.py`) - **This module** - Compare and identify discrepancies
4. **MD File Update** (future task) - Update MD files to match POC annotations
5. **Validation** (future task) - Verify synchronization is complete

## API Reference

### Classes

- `AnnotationMatcher`: Main matching class
- `MatchingResult`: Result of matching operation
- `AnnotationMatch`: Individual annotation match
- `MatchType`: Enum of match types
- `TextNormalizer`: Text normalization utilities

### Functions

- `match_annotations(poc_metadata, md_metadata)`: Match annotations for a section
- `is_synchronized(poc_metadata, md_metadata)`: Quick synchronization check

See module docstrings for detailed API documentation.
