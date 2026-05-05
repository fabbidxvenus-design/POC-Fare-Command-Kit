# MD-POC Annotation Synchronization Script

This script synchronizes MD design specification files with POC screenshots, ensuring that annotation numbering and positions in MD files match the corresponding POC screenshot annotations (ground truth).

## Overview

The synchronization script integrates all components of the md-poc-annotation-sync bugfix:
1. **POC Annotation Extraction** - Extracts annotation metadata from POC screenshots
2. **MD Annotation Parsing** - Parses MD files to locate annotation references
3. **Annotation Matching** - Matches POC annotations to MD annotations by element name
4. **MD File Updating** - Updates MD files to synchronize with POC annotations
5. **Validation and Reporting** - Validates updates and generates reports

## Usage

### Basic Usage

```bash
# Sync all affected files
python -m v8_md_to_xlsx.sync_md_poc_annotations --all

# Sync specific file
python -m v8_md_to_xlsx.sync_md_poc_annotations --md-file design-specs/DriverMaster-基本設計_v2.md

# Dry-run mode (preview changes without modifying files)
python -m v8_md_to_xlsx.sync_md_poc_annotations --all --dry-run

# Verbose logging
python -m v8_md_to_xlsx.sync_md_poc_annotations --all --verbose
```

### Command-Line Options

#### Input Options (required, mutually exclusive)
- `--all` - Sync all affected MD files
- `--md-file MD_FILE` - Path to specific MD file to sync

#### Directory Options
- `--design-specs-dir DESIGN_SPECS_DIR` - Directory containing MD design spec files (default: `design-specs`)
- `--poc-root-dir POC_ROOT_DIR` - Root directory containing POC screenshots (default: `screens-v8/POC`)

#### Behavior Options
- `--dry-run` - Preview changes without modifying files
- `--no-backup` - Do not create backup files before modification (default: backups are created)
- `--verbose`, `-v` - Enable verbose logging

### Affected Files

The script processes the following MD files and their corresponding POC directories:

| MD File | POC Directory |
|---------|---------------|
| `DriverMaster-基本設計_v2.md` | `DriverMaster` |
| `TokuisakiMaster-基本設計_v2.md` | `TokuisakiMaster` |
| `InvoiceRegistration-基本設計_v2.md` | `InvoiceRegistration` |
| `InvoiceTableRegistration-基本設計_v2.md` | `InvoiceTableRegistration` |
| `KeyboardInvoiceRegistration-基本設計_v2.md` | `KeyboardInvoiceRegistration` |
| `OkurijoHaisyaEdit-基本設計_v2.md` | `OkurijoHaisyaEdit` |

## How It Works

### 1. POC Annotation Extraction
The script extracts annotation metadata from POC screenshots:
- Parses POC screenshot filenames to identify screen sections (e.g., `s1-141-search-area.png` → section 1.4.1)
- Uses image analysis to detect numbered annotation markers (placeholder - currently returns empty)
- Builds annotation metadata structure with section IDs, annotation numbers, and element names

### 2. MD Annotation Parsing
The script parses MD design spec files:
- Finds subsections under "表示項目" (Display Items)
- Parses tables in each subsection
- Extracts annotation numbers (No. column) and element names (項目名 column)
- Builds MD annotation metadata structure

### 3. Annotation Matching
The script matches POC annotations to MD annotations:
- Uses fuzzy matching for Japanese text (handles full-width vs half-width characters)
- Identifies mismatches (same element, different annotation number)
- Identifies missing annotations (POC has annotation but MD does not)
- Identifies extra annotations (MD has annotation but POC does not)

### 4. MD File Updating
The script updates MD files to synchronize with POC:
- Updates mismatched annotation numbers to match POC
- Adds missing annotations as new table rows
- Removes extra annotations (or flags for manual review)
- Preserves all non-annotation content (text, formatting, structure)
- Creates backups before modification

### 5. Validation and Reporting
The script validates updates and generates reports:
- Re-parses updated MD files to verify annotations now match POC
- Generates diff reports showing before/after changes
- Flags any unresolved mismatches for manual review
- Verifies markdown syntax is valid after updates

## Output

### Dry-Run Mode
In dry-run mode, the script previews changes without modifying files:

```
================================================================================
DRY-RUN PREVIEW: Changes that would be made
================================================================================

Section 1.4.1:
  • UPDATE: Annotation 1 → 2 for '業者'
  • ADD: Annotation 3 for 'ドライバーCD'
  • REMOVE: Annotation 5 for '削除フラグ'

================================================================================
To apply these changes, run without --dry-run flag
================================================================================
```

### Normal Mode
In normal mode, the script applies changes and generates validation reports:

```
2026-05-02 00:24:25 - __main__ - INFO - Starting synchronization of all affected files
2026-05-02 00:24:25 - __main__ - INFO - Design specs directory: design-specs
2026-05-02 00:24:25 - __main__ - INFO - POC root directory: screens-v8/POC
2026-05-02 00:24:25 - __main__ - INFO - Dry-run mode: False

================================================================================
Processing: DriverMaster-基本設計_v2.md
================================================================================
2026-05-02 00:24:25 - __main__ - INFO - Syncing MD file: design-specs/DriverMaster-基本設計_v2.md
2026-05-02 00:24:25 - __main__ - INFO - POC directory: screens-v8/POC/DriverMaster
2026-05-02 00:24:25 - __main__ - INFO - Step 1: Extracting POC annotations...
2026-05-02 00:24:25 - __main__ - INFO - Found 4 POC screenshots
2026-05-02 00:24:25 - __main__ - INFO - Step 2: Parsing MD annotations...
2026-05-02 00:24:25 - __main__ - INFO - Found 3 MD sections
2026-05-02 00:24:25 - __main__ - INFO - Step 3: Matching annotations...
2026-05-02 00:24:25 - __main__ - INFO -   Section 1.4.1:
2026-05-02 00:24:25 - __main__ - INFO -     - Exact matches: 10
2026-05-02 00:24:25 - __main__ - INFO -     - Mismatches: 2
2026-05-02 00:24:25 - __main__ - INFO -     - Missing in MD: 1
2026-05-02 00:24:25 - __main__ - INFO -     - Extra in MD: 0
2026-05-02 00:24:25 - __main__ - INFO -     - Synchronized: False
2026-05-02 00:24:25 - __main__ - INFO - Step 4: Updating MD file...
2026-05-02 00:24:25 - __main__ - INFO -   Updating section 1.4.1...
2026-05-02 00:24:25 - __main__ - INFO -     ✓ Update successful (3 actions)
2026-05-02 00:24:25 - __main__ - INFO -   Validating section 1.4.1...
2026-05-02 00:24:25 - __main__ - INFO -     ✓ Validation passed

================================================================================
Summary for DriverMaster-基本設計_v2.md
================================================================================
Sections processed: 3
  - Passed: 3
  - Warnings: 0
  - Failed: 0
Total issues: 0
Unresolved mismatches: 0
```

### Exit Codes
- `0` - Success (all validations passed)
- `1` - Failure (one or more validations failed)
- `130` - Interrupted by user (Ctrl+C)

## Backup Files

By default, the script creates backup files before modifying MD files:
- Backup filename format: `{original_filename}.backup_{timestamp}.md`
- Example: `DriverMaster-基本設計_v2.backup_20260502_002425.md`
- To disable backups, use the `--no-backup` flag

## Error Handling

The script handles various error conditions:
- **MD file not found** - Logs error and skips file
- **POC directory not found** - Logs error and skips file
- **No POC annotations found** - Logs warning and skips file
- **No MD annotations found** - Logs warning and skips file
- **Backup creation failed** - Logs error and aborts update
- **MD file read/write failed** - Logs error and aborts update
- **Validation failed** - Logs error and reports unresolved mismatches

## Requirements

The script requires the following components (already implemented):
- `capturer.poc_annotation_extractor` - POC annotation extraction
- `parser.md_annotation_parser` - MD annotation parsing
- `matcher.annotation_matcher` - Annotation matching
- `updater.md_file_updater` - MD file updating
- `updater.validation_reporter` - Validation and reporting

## Limitations

### Current Limitations
1. **POC Annotation Detection** - The POC annotation detector is currently a placeholder that returns empty annotations. A production implementation would use:
   - OpenCV for circle detection (`cv2.HoughCircles`)
   - OCR (pytesseract or easyocr) for number recognition
   - Color-based filtering to isolate red annotation markers

2. **Element Name Matching** - The fuzzy matching algorithm uses Levenshtein distance, which may not handle all Japanese text variations perfectly. Manual review may be needed for ambiguous matches.

3. **Table Structure** - The script assumes MD tables follow a specific format with "No." and "項目名" columns. Tables with different structures may not be parsed correctly.

### Workarounds
- For POC annotation detection, consider using filename patterns or manual annotation metadata files as a fallback
- For ambiguous matches, the script flags them for manual review in the validation report
- For non-standard table structures, consider updating the MD file to match the expected format before running the script

## Examples

### Example 1: Dry-Run All Files
```bash
python -m v8_md_to_xlsx.sync_md_poc_annotations --all --dry-run
```

This previews all changes without modifying any files.

### Example 2: Sync Specific File with Verbose Logging
```bash
python -m v8_md_to_xlsx.sync_md_poc_annotations \
  --md-file design-specs/DriverMaster-基本設計_v2.md \
  --verbose
```

This syncs a specific file with detailed logging output.

### Example 3: Sync All Files Without Backups
```bash
python -m v8_md_to_xlsx.sync_md_poc_annotations --all --no-backup
```

This syncs all files without creating backup files (not recommended).

### Example 4: Custom Directories
```bash
python -m v8_md_to_xlsx.sync_md_poc_annotations \
  --all \
  --design-specs-dir /path/to/design-specs \
  --poc-root-dir /path/to/POC
```

This syncs files from custom directories.

## Troubleshooting

### Issue: "MD file not found"
**Solution**: Verify the MD file exists in the design-specs directory and the filename matches exactly (including Japanese characters).

### Issue: "POC directory not found"
**Solution**: Verify the POC directory exists in the screens-v8/POC directory and the directory name matches the expected name.

### Issue: "No POC annotations found"
**Solution**: This is expected with the current placeholder implementation. The POC annotation detector needs to be implemented with actual image analysis.

### Issue: "Validation failed - unresolved mismatches"
**Solution**: Review the validation report to identify unresolved mismatches. These may require manual review and correction.

### Issue: Unicode encoding errors on Windows
**Solution**: Ensure your terminal supports UTF-8 encoding. You can set the environment variable `PYTHONIOENCODING=utf-8` before running the script.

## See Also

- [Design Document](.kiro/specs/md-poc-annotation-sync/design.md)
- [Bugfix Requirements](.kiro/specs/md-poc-annotation-sync/bugfix.md)
- [Implementation Tasks](.kiro/specs/md-poc-annotation-sync/tasks.md)
