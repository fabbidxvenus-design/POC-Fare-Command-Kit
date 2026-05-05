# MD Annotation Parser

## Overview

The MD Annotation Parser is a module for extracting annotation metadata from MD design specification files. It was implemented as part of the `md-poc-annotation-sync` bugfix (Task 3.2).

## Purpose

This parser extracts annotation information from MD files to enable comparison with POC screenshot annotations. It identifies:
- Annotation numbers (from "No." column in tables)
- Element names (from "項目名" column)
- Section identifiers and names

## Module Structure

### Core Classes

#### `MDAnnotation`
Represents a single annotation in an MD file.

**Attributes:**
- `number` (int): Annotation number (e.g., 1, 2, 3)
- `element_name` (str): Name of the UI element (e.g., "業者", "ドライバーCD")
- `section` (str): Section name (e.g., "検索条件エリア", "編集フォーム")

**Methods:**
- `to_dict()`: Convert to dictionary representation
- `__eq__()`: Equality comparison

#### `MDAnnotationMetadata`
Annotation metadata for a specific section in an MD file.

**Attributes:**
- `section_id` (str): Section identifier (e.g., "1.4.1", "1.4.2")
- `section_name` (str): Human-readable section name (e.g., "検索条件エリア")
- `annotations` (list[MDAnnotation]): List of annotations in this section

**Methods:**
- `to_dict()`: Convert to dictionary representation

### Main Functions

#### `parse_md_annotations(md_file_path: Path) -> list[MDAnnotationMetadata]`
Parse MD design spec file and extract annotation metadata.

**Process:**
1. Reads the MD file
2. Finds subsections under "表示項目" (Display Items)
3. Parses tables in each subsection
4. Extracts annotation numbers (No. column) and element names (項目名 column)
5. Builds annotation metadata structure

**Returns:** List of `MDAnnotationMetadata` objects, one per subsection

**Raises:**
- `FileNotFoundError`: If MD file does not exist
- `ValueError`: If MD file has malformed structure

#### `parse_md_annotations_by_section(md_file_path: Path, section_filter: str | None = None) -> dict[str, list[MDAnnotation]]`
Parse MD annotations and return as a dictionary keyed by section name.

**Parameters:**
- `md_file_path`: Path to MD design specification file
- `section_filter`: Optional section name filter (e.g., "検索条件エリア")

**Returns:** Dictionary mapping section names to lists of annotations

#### `get_annotation_count(md_file_path: Path) -> dict[str, int]`
Get annotation counts per section in an MD file.

**Returns:** Dictionary mapping section names to annotation counts

#### `find_annotation_by_element_name(md_file_path: Path, element_name: str, section_name: str | None = None) -> MDAnnotation | None`
Find an annotation by element name.

**Parameters:**
- `md_file_path`: Path to MD design specification file
- `element_name`: Element name to search for (e.g., "業者", "ドライバーCD")
- `section_name`: Optional section name to narrow search

**Returns:** `MDAnnotation` object if found, None otherwise

## Usage Examples

### Basic Parsing

```python
from pathlib import Path
from v8_md_to_xlsx.parser import parse_md_annotations

# Parse annotations from an MD file
md_file = Path("v8_md_to_xlsx/design-specs/DriverMaster-基本設計_v2.md")
metadata_list = parse_md_annotations(md_file)

# Iterate through sections
for metadata in metadata_list:
    print(f"Section: {metadata.section_name} ({metadata.section_id})")
    print(f"  Annotations: {len(metadata.annotations)}")
    for ann in metadata.annotations:
        print(f"    {ann.number}: {ann.element_name}")
```

### Get Annotation Counts

```python
from pathlib import Path
from v8_md_to_xlsx.parser import get_annotation_count

md_file = Path("v8_md_to_xlsx/design-specs/DriverMaster-基本設計_v2.md")
counts = get_annotation_count(md_file)

for section_name, count in counts.items():
    print(f"{section_name}: {count} annotations")
```

### Find Specific Annotation

```python
from pathlib import Path
from v8_md_to_xlsx.parser import find_annotation_by_element_name

md_file = Path("v8_md_to_xlsx/design-specs/DriverMaster-基本設計_v2.md")
annotation = find_annotation_by_element_name(md_file, "業者")

if annotation:
    print(f"Found: {annotation.element_name} (No. {annotation.number}) in {annotation.section}")
```

### Parse by Section

```python
from pathlib import Path
from v8_md_to_xlsx.parser import parse_md_annotations_by_section

md_file = Path("v8_md_to_xlsx/design-specs/DriverMaster-基本設計_v2.md")
annotations_by_section = parse_md_annotations_by_section(
    md_file,
    section_filter="検索条件エリア"
)

search_annotations = annotations_by_section["検索条件エリア"]
for ann in search_annotations:
    print(f"{ann.number}: {ann.element_name}")
```

## Edge Cases Handled

1. **Missing "No." column**: Rows without annotation numbers are skipped
2. **Non-numeric "No." values**: Rows with non-numeric annotation numbers (e.g., "-", "N/A") are skipped
3. **Missing "項目名" column**: Element name defaults to "(未記載)"
4. **Malformed tables**: Parser gracefully handles tables with inconsistent formatting
5. **No subsections found**: Returns empty list if no "表示項目" subsections exist
6. **Section title variations**: Handles section titles with or without English translations in parentheses

## Testing

The module includes comprehensive test coverage:

### Unit Tests (`test_md_annotation_parser.py`)
- 13 unit tests covering core functionality
- Tests for parsing, searching, counting, and edge cases
- Tests for data structure conversions (to_dict)

### Integration Tests (`test_md_annotation_integration.py`)
- 27 integration tests covering all affected MD files
- Parameterized tests for all 6 affected files from bugfix spec
- Tests for annotation validity, counts, and structure

**Total: 40 tests, all passing**

## Affected Files

The parser has been tested on all affected MD files from the bugfix spec:
1. DriverMaster-基本設計_v2.md
2. TokuisakiMaster-基本設計_v2.md
3. InvoiceRegistration-基本設計_v2.md
4. InvoiceTableRegistration-基本設計_v2.md
5. KeyboardInvoiceRegistration-基本設計_v2.md
6. OkurijoHaisyaEdit-基本設計_v2.md

## Implementation Details

### Dependencies
- `pathlib.Path`: File path handling
- `re`: Regular expression parsing for section titles
- `v8_md_to_xlsx.parser.section_extractor`: Finding subsections in MD files
- `v8_md_to_xlsx.parser.table_parser`: Parsing markdown tables

### Design Decisions

1. **Reuse Existing Parsers**: Leverages existing `section_extractor` and `table_parser` modules for consistency
2. **Immutable Data Structures**: `MDAnnotation` and `MDAnnotationMetadata` are designed as data classes with clear structure
3. **Defensive Parsing**: Handles edge cases gracefully without raising exceptions for malformed data
4. **Type Hints**: Full type annotations for better IDE support and type checking
5. **Comprehensive Documentation**: Docstrings for all public functions and classes

## Next Steps

This parser is part of Task 3.2 in the md-poc-annotation-sync bugfix implementation. The next tasks will:
- Task 3.3: Implement annotation matching algorithm (compare MD annotations with POC annotations)
- Task 3.4: Implement MD file update logic (synchronize MD annotations to match POC)
- Task 3.5: Implement validation and reporting
- Task 3.6: Create synchronization script

## Related Files

- **Implementation**: `v8_md_to_xlsx/parser/md_annotation_parser.py`
- **Unit Tests**: `v8_md_to_xlsx/tests/test_md_annotation_parser.py`
- **Integration Tests**: `v8_md_to_xlsx/tests/test_md_annotation_integration.py`
- **Package Export**: `v8_md_to_xlsx/parser/__init__.py`
- **Spec**: `.kiro/specs/md-poc-annotation-sync/`
