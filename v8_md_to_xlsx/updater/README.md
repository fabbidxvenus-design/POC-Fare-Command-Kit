# MD File Updater Module

This module provides functionality to update MD design specification files to synchronize annotations with POC screenshots (ground truth).

## Overview

The MD File Updater is part of the md-poc-annotation-sync bugfix implementation. It updates MD files based on annotation matching results to ensure that MD annotations exactly match POC screenshot annotations.

**Validates: Requirements 2.1, 2.2, 2.3, 3.1, 3.2, 3.3**

## Features

- **Update Mismatched Annotations**: Changes annotation numbers in MD files to match POC
- **Add Missing Annotations**: Adds new table rows for annotations present in POC but missing in MD
- **Remove Extra Annotations**: Removes table rows for annotations in MD but not in POC
- **Preserve Content**: Maintains all non-annotation content (text, formatting, structure)
- **Preserve Formatting**: Keeps markdown table formatting (column alignment, syntax)
- **Create Backups**: Automatically creates timestamped backups before modification

## Usage

### Basic Usage

```python
from pathlib import Path
from v8_md_to_xlsx.updater import update_md_file
from v8_md_to_xlsx.matcher import match_annotations
from v8_md_to_xlsx.parser import parse_md_annotations
from v8_md_to_xlsx.capturer import extract_poc_annotations

# Parse MD annotations
md_file = Path("design-specs/DriverMaster-基本設計_v2.md")
md_metadata_list = parse_md_annotations(md_file)
md_metadata = md_metadata_list[0]  # Get first section

# Extract POC annotations
poc_screenshot = Path("screens-v8/POC/DriverMaster/s1-141-search-area.png")
poc_metadata = extract_poc_annotations(poc_screenshot)

# Match annotations
matching_result = match_annotations(poc_metadata, md_metadata)

# Update MD file
result = update_md_file(md_file, matching_result, md_metadata)

if result.success:
    print(f"Successfully updated {md_file}")
    print(f"Backup created at: {result.backup_path}")
    print(f"Actions performed: {len(result.actions)}")
    for action, description in result.actions:
        print(f"  - {action.value}: {description}")
else:
    print(f"Update failed: {result.error_message}")
```

### Advanced Usage

```python
from v8_md_to_xlsx.updater import MDFileUpdater, UpdateAction

# Create updater with custom settings
updater = MDFileUpdater(create_backups=True)

# Update multiple sections
for md_metadata in md_metadata_list:
    # Match with corresponding POC metadata
    matching_result = match_annotations(poc_metadata, md_metadata)
    
    # Update the section
    result = updater.update_from_matching_result(
        md_file,
        matching_result,
        md_metadata
    )
    
    # Process results
    if result.success:
        # Count different types of actions
        updates = sum(1 for a, _ in result.actions if a == UpdateAction.UPDATE_NUMBER)
        additions = sum(1 for a, _ in result.actions if a == UpdateAction.ADD_ROW)
        removals = sum(1 for a, _ in result.actions if a == UpdateAction.REMOVE_ROW)
        
        print(f"Section {result.section_id}:")
        print(f"  - Updated: {updates}")
        print(f"  - Added: {additions}")
        print(f"  - Removed: {removals}")
```

## API Reference

### Classes

#### `MDFileUpdater`

Main class for updating MD files.

**Constructor:**
```python
MDFileUpdater(create_backups: bool = True)
```

**Methods:**
- `update_from_matching_result(md_file_path, matching_result, md_metadata) -> UpdateResult`
  - Updates an MD file based on annotation matching results

#### `UpdateResult`

Result of an MD file update operation.

**Attributes:**
- `md_file_path: Path` - Path to the updated MD file
- `backup_path: Optional[Path]` - Path to the backup file (if created)
- `section_id: str` - Section identifier that was updated
- `actions: List[Tuple[UpdateAction, str]]` - List of actions performed
- `success: bool` - Whether the update was successful
- `error_message: Optional[str]` - Error message if update failed

#### `UpdateAction` (Enum)

Types of update actions:
- `UPDATE_NUMBER` - Updated annotation number
- `ADD_ROW` - Added new table row
- `REMOVE_ROW` - Removed table row
- `NO_CHANGE` - No change needed

### Functions

#### `update_md_file()`

Convenience function for updating an MD file.

```python
update_md_file(
    md_file_path: Path,
    matching_result: MatchingResult,
    md_metadata: MDAnnotationMetadata,
    create_backup: bool = True
) -> UpdateResult
```

#### `create_backup()`

Create a timestamped backup of an MD file.

```python
create_backup(md_file_path: Path) -> Path
```

## Update Logic

The updater processes annotation matches in the following order:

1. **Exact Matches**: Keep rows unchanged
2. **Mismatches**: Update annotation numbers to match POC
3. **Missing in MD**: Add new table rows with POC annotation numbers
4. **Extra in MD**: Remove table rows not present in POC
5. **Ambiguous Matches**: Keep rows unchanged, flag for manual review

After processing all matches, the updater:
- Sorts table rows by annotation number
- Preserves table formatting (pipes, alignment)
- Maintains all non-annotation content
- Writes the updated content back to disk

## Preservation Guarantees

The updater guarantees that the following content is preserved:

- **Section Headers**: All markdown headers remain unchanged
- **Descriptive Text**: All text outside tables is preserved
- **Table Structure**: Column headers and separator rows are maintained
- **Non-Annotation Columns**: All columns except "No." are preserved
- **Other Sections**: Sections not being updated remain completely unchanged
- **Markdown Formatting**: Indentation, line breaks, and syntax are preserved

## Backup Files

Backup files are created with the following naming convention:

```
{original_name}.backup_{timestamp}.md
```

Example:
```
DriverMaster-基本設計_v2.backup_20260330_143052.md
```

Backups contain an exact copy of the original file before any modifications.

## Error Handling

The updater handles the following error conditions:

- **File Not Found**: Returns `UpdateResult` with `success=False`
- **Backup Creation Failed**: Returns error before attempting update
- **Read/Write Errors**: Returns error with descriptive message
- **Section Not Found**: Logs warning, returns with no changes
- **Table Not Found**: Logs warning, returns with no changes

## Testing

The module includes comprehensive tests:

- **Unit Tests**: `tests/unit/test_updater/test_md_file_updater.py`
  - Test individual update operations
  - Test table parsing and manipulation
  - Test row creation, update, and removal

- **Integration Tests**: `tests/integration/test_md_updater_integration.py`
  - Test complete update workflow
  - Test preservation of non-annotation content
  - Test handling of missing/extra annotations

Run tests with:
```bash
pytest v8_md_to_xlsx/tests/unit/test_updater/ -v
pytest v8_md_to_xlsx/tests/integration/test_md_updater_integration.py -v
```

## Implementation Notes

### Table Parsing

The updater uses a simple pipe-based parser to extract table cells:
- Splits rows by `|` character
- Strips leading/trailing whitespace
- Handles escaped pipes (`\|`)

### Row Identification

Rows are identified by annotation number in the "No." column:
- Finds the "No." column index in the header
- Extracts annotation numbers from data rows
- Matches rows by annotation number

### Row Sorting

After updates, rows are sorted by annotation number to maintain logical order.

### Formatting Preservation

The updater reconstructs table rows with consistent formatting:
- Uses `| cell | cell |` format
- Maintains single space padding around cells
- Preserves column count

## Future Enhancements

Potential improvements for future versions:

- Support for multiple tables per section
- Configurable row sorting (by annotation number, element name, etc.)
- Dry-run mode to preview changes without modifying files
- Diff generation to show before/after comparison
- Support for different table formats (e.g., grid tables)
- Validation of updated MD files (syntax checking)

## Related Modules

- **Parser Module** (`v8_md_to_xlsx/parser/`): Parses MD files to extract annotations
- **Matcher Module** (`v8_md_to_xlsx/matcher/`): Matches POC and MD annotations
- **Capturer Module** (`v8_md_to_xlsx/capturer/`): Extracts annotations from POC screenshots

## License

This module is part of the v8_md_to_xlsx project.
