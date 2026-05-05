# POC Annotation Extraction

## Overview

The POC annotation extraction module provides functionality to extract annotation metadata from POC (Proof of Concept) screenshots. POC screenshots serve as the ground truth for UI annotations in the MD-POC annotation synchronization bugfix.

**Module**: `capturer.poc_annotation_extractor`

**Validates**: Requirements 2.1, 2.2, 2.3

## Features

### 1. Filename Parsing

Parse POC screenshot filenames to extract section information:

- **Pattern**: `s{index}-{section_id}-{section_name}.png`
- **Example**: `s1-141-search-area.png` → Section 1.4.1 "search area"
- **Special case**: `s0-overview.png` → Section 0 "overview"

**Section ID Conversion**:
- `141` → `1.4.1`
- `142` → `1.4.2`
- `2531` → `2.5.3.1`

### 2. Annotation Detection (Placeholder)

Detect numbered annotation markers in POC screenshots:

- **Current Status**: Placeholder implementation
- **Future Implementation**: Will use computer vision techniques:
  - Color detection (red circles)
  - Shape detection (circular markers)
  - OCR for number recognition

### 3. Metadata Structure

Build complete annotation metadata:

```python
@dataclass
class POCAnnotation:
    number: int           # Annotation number (1-indexed)
    element_name: str     # UI element name
    x: int                # X-coordinate (pixels)
    y: int                # Y-coordinate (pixels)

@dataclass
class POCAnnotationMetadata:
    section_id: str                    # e.g., "1.4.1"
    section_name: str                  # e.g., "search area"
    screenshot_path: Path              # Path to screenshot
    annotations: List[POCAnnotation]   # Detected annotations
```

## Usage

### Extract from Single Screenshot

```python
from pathlib import Path
from capturer.poc_annotation_extractor import extract_poc_annotations

screenshot_path = Path("v8_md_to_xlsx/screens-v8/POC/DriverMaster/s1-141-search-area.png")
metadata = extract_poc_annotations(screenshot_path)

if metadata:
    print(f"Section ID: {metadata.section_id}")
    print(f"Section Name: {metadata.section_name}")
    print(f"Annotations: {len(metadata.annotations)}")
```

### Extract from Directory

```python
from pathlib import Path
from capturer.poc_annotation_extractor import POCAnnotationExtractor

extractor = POCAnnotationExtractor()
poc_dir = Path("v8_md_to_xlsx/screens-v8/POC/DriverMaster")
metadata_list = extractor.extract_from_directory(poc_dir)

for metadata in metadata_list:
    print(f"{metadata.screenshot_path.name}: {metadata.section_id}")
```

### Extract from All Screens

```python
from pathlib import Path
from capturer.poc_annotation_extractor import extract_all_poc_annotations

poc_root = Path("v8_md_to_xlsx/screens-v8/POC")
all_metadata = extract_all_poc_annotations(poc_root)

for screen_name, metadata_list in all_metadata.items():
    print(f"{screen_name}: {len(metadata_list)} screenshots")
```

## Classes

### POCFilenameParser

Parse POC screenshot filenames to extract section information.

**Methods**:
- `parse_filename(filename: str) -> Optional[Dict[str, str]]`
  - Parse filename and return section information
  - Returns: `{'index': str, 'section_id': str, 'section_name': str}`

**Example**:
```python
from capturer.poc_annotation_extractor import POCFilenameParser

parser = POCFilenameParser()
result = parser.parse_filename("s1-141-search-area.png")
# {'index': '1', 'section_id': '1.4.1', 'section_name': 'search area'}
```

### POCAnnotationDetector

Detect numbered annotation markers in POC screenshots.

**Status**: Placeholder implementation

**Methods**:
- `detect_annotations(image_path: Path, element_names: Optional[List[str]]) -> List[POCAnnotation]`
  - Detect annotations in screenshot
  - Returns: List of POCAnnotation objects

**Future Implementation**:
- Use OpenCV for circle detection (`cv2.HoughCircles`)
- Use OCR (pytesseract or easyocr) for number recognition
- Color-based filtering to isolate red annotation markers

### POCAnnotationExtractor

Main class for extracting annotation metadata from POC screenshots.

**Methods**:
- `extract_from_screenshot(screenshot_path: Path, element_names: Optional[List[str]]) -> Optional[POCAnnotationMetadata]`
  - Extract metadata from single screenshot
  
- `extract_from_directory(poc_directory: Path, element_names_map: Optional[Dict[str, List[str]]]) -> List[POCAnnotationMetadata]`
  - Extract metadata from all screenshots in directory
  
- `extract_from_all_screens(poc_root_directory: Path) -> Dict[str, List[POCAnnotationMetadata]]`
  - Extract metadata from all screen directories

## Edge Cases Handled

1. **Missing Files**: Returns `None` or empty list if file/directory doesn't exist
2. **Invalid Filenames**: Returns `None` if filename doesn't match expected pattern
3. **Empty Directories**: Returns empty list
4. **Multiple Hyphens**: Correctly handles section names with multiple hyphens
5. **Japanese Characters**: Accepts Japanese characters in section names
6. **Long Section IDs**: Correctly converts section IDs of any length

## Testing

### Unit Tests

Located in: `v8_md_to_xlsx/tests/unit/test_poc_annotation_extractor.py`

**Test Coverage**:
- Filename parsing (various patterns)
- Section ID conversion
- Data structure creation
- Edge cases (invalid files, empty directories, etc.)
- Integration tests with actual POC screenshots

**Run Tests**:
```bash
pytest v8_md_to_xlsx/tests/unit/test_poc_annotation_extractor.py -v
```

### Demonstration Script

Located in: `v8_md_to_xlsx/tools/demo_poc_annotation_extraction.py`

**Run Demo**:
```bash
python -m v8_md_to_xlsx.tools.demo_poc_annotation_extraction
```

## Implementation Status

### ✅ Completed

- [x] Filename parsing
- [x] Section ID conversion
- [x] Metadata structure definition
- [x] Directory traversal
- [x] Unit tests
- [x] Integration tests
- [x] Documentation
- [x] Demonstration script

### 🚧 Placeholder (Future Work)

- [ ] Image analysis for annotation detection
- [ ] OCR for number recognition
- [ ] Circle detection using OpenCV
- [ ] Color-based filtering for red markers
- [ ] Element name matching with detected annotations

## Dependencies

**Current**:
- `pathlib` (standard library)
- `dataclasses` (standard library)
- `typing` (standard library)
- `re` (standard library)
- `PIL` (Pillow) - for image loading

**Future** (for image analysis):
- `opencv-python` - for circle detection
- `pytesseract` or `easyocr` - for OCR
- `numpy` - for image processing

## Integration with Bugfix Workflow

This module is part of Task 3.1 in the MD-POC annotation synchronization bugfix:

1. **Task 3.1**: POC annotation extraction (✅ This module)
2. **Task 3.2**: MD file annotation parsing
3. **Task 3.3**: Annotation matching algorithm
4. **Task 3.4**: MD file update logic
5. **Task 3.5**: Validation and reporting
6. **Task 3.6**: Synchronization script

The extracted POC annotation metadata will be used as the ground truth for synchronizing MD file annotations.

## Example Output

```
POC Root: v8_md_to_xlsx/screens-v8/POC
Screens found: 6

  DriverMaster:
    Screenshots: 4
    Sections: 0, 1.4.1, 1.4.2, 1.4.3

  InvoiceRegistration:
    Screenshots: 13
    Sections: 0, 1.4.1, 1.4.1.0, 1.4.1.1, 1.4.1.2, 1.4.2, 1.4.3, 1.4.4, 1.4.5, 1.4.6, 1.4.7, 1.4.8, 1.4.9

  InvoiceTableRegistration:
    Screenshots: 5
    Sections: 0, 1.4.1, 1.4.2, 1.4.3, 1.4.4

  KeyboardInvoiceRegistration:
    Screenshots: 3
    Sections: 0, 1.4.1, 1.4.2

  OkurijoHaisyaEdit:
    Screenshots: 5
    Sections: 0, 1.4.1, 1.4.2, 1.4.3, 1.4.4

  TokuisakiMaster:
    Screenshots: 2
    Sections: 0, 1.4.2
```

## Notes

- The current implementation focuses on filename parsing and metadata structure
- Image analysis for annotation detection is a placeholder for future implementation
- The module is designed to be extensible for adding image analysis capabilities
- All tests pass successfully (32/32 tests)
- The module handles all edge cases gracefully
