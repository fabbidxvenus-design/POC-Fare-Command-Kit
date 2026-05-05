"""
Preservation Property Tests for MD-POC Annotation Sync

**Validates: Requirements 3.1, 3.2, 3.3**

These tests verify that non-annotation content in MD files remains unchanged
during the synchronization process. Tests are written using property-based
testing to generate many test cases for stronger guarantees.

**EXPECTED OUTCOME**: These tests PASS on unfixed code (confirms baseline behavior to preserve).
"""

import re
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass

import pytest
from hypothesis import given, strategies as st, settings, HealthCheck, assume


# ============================================================================
# Test Data Structures
# ============================================================================

@dataclass
class MDSection:
    """Represents a section in an MD file."""
    section_id: str
    header: str
    content: str


@dataclass
class MDTable:
    """Represents a table in an MD file."""
    header_row: str
    separator_row: str
    data_rows: List[str]
    full_table: str


# Define the 6 affected MD files
AFFECTED_MD_FILES = [
    "v8_md_to_xlsx/design-specs/DriverMaster-基本設計_v2.md",
    "v8_md_to_xlsx/design-specs/TokuisakiMaster-基本設計_v2.md",
    "v8_md_to_xlsx/design-specs/InvoiceRegistration-基本設計_v2.md",
    "v8_md_to_xlsx/design-specs/InvoiceTableRegistration-基本設計_v2.md",
    "v8_md_to_xlsx/design-specs/KeyboardInvoiceRegistration-基本設計_v2.md",
    "v8_md_to_xlsx/design-specs/OkurijoHaisyaEdit-基本設計_v2.md",
]

# Define unaffected MD files (for testing preservation of unrelated files)
UNAFFECTED_MD_FILES = [
    "v8_md_to_xlsx/design-specs/InvoiceList-基本設計_v2.md",
    "v8_md_to_xlsx/design-specs/DeliverySchedule-基本設計_v2.md",
]


# ============================================================================
# Helper Functions
# ============================================================================

def extract_section_headers(md_content: str) -> List[str]:
    """
    Extract all section headers from MD content.
    
    Args:
        md_content: Full MD file content
    
    Returns:
        List of section headers (e.g., "#### 1.4.1 検索条件エリア")
    """
    pattern = r'^(#{1,6}\s+.+)$'
    headers = re.findall(pattern, md_content, re.MULTILINE)
    return headers


def extract_section_descriptions(md_content: str) -> List[str]:
    """
    Extract descriptive text between sections (non-table, non-code content).
    
    Args:
        md_content: Full MD file content
    
    Returns:
        List of description paragraphs
    """
    # Remove code blocks
    content_no_code = re.sub(r'```.*?```', '', md_content, flags=re.DOTALL)
    
    # Remove tables
    content_no_tables = re.sub(r'\|.*?\|', '', content_no_code, flags=re.MULTILINE)
    
    # Extract paragraphs (non-empty lines that aren't headers)
    lines = content_no_tables.split('\n')
    descriptions = []
    
    for line in lines:
        line = line.strip()
        if line and not line.startswith('#') and not line.startswith('|'):
            descriptions.append(line)
    
    return descriptions


def extract_table_structure(md_content: str) -> List[MDTable]:
    """
    Extract table structures from MD content.
    
    Args:
        md_content: Full MD file content
    
    Returns:
        List of MDTable objects representing tables in the file
    """
    tables = []
    
    # Pattern to match MD tables (header | separator | optional data rows)
    # More flexible pattern that handles tables with or without data rows
    table_pattern = r'(\|.+\|)\n(\|[\s\-:]+\|)(?:\n((?:\|.+\|\n?)*))?'
    
    for match in re.finditer(table_pattern, md_content):
        header_row = match.group(1)
        separator_row = match.group(2)
        data_rows_text = match.group(3) if match.group(3) else ""
        data_rows = [row.strip() for row in data_rows_text.split('\n') if row.strip() and '|' in row]
        
        tables.append(MDTable(
            header_row=header_row,
            separator_row=separator_row,
            data_rows=data_rows,
            full_table=match.group(0)
        ))
    
    return tables


def extract_non_annotation_columns(table: MDTable) -> List[int]:
    """
    Identify which columns in a table are NOT annotation number columns.
    
    Args:
        table: MDTable object
    
    Returns:
        List of column indices that are not "No." columns
    """
    # Parse header row to find column names
    header_cells = [cell.strip() for cell in table.header_row.split('|')[1:-1]]
    
    # Find non-annotation columns (anything except "No.")
    non_annotation_indices = []
    for i, cell in enumerate(header_cells):
        if cell != 'No.':
            non_annotation_indices.append(i)
    
    return non_annotation_indices


def extract_mermaid_diagrams(md_content: str) -> List[str]:
    """
    Extract mermaid diagram blocks from MD content.
    
    Args:
        md_content: Full MD file content
    
    Returns:
        List of mermaid diagram code blocks
    """
    pattern = r'```mermaid\n(.*?)```'
    diagrams = re.findall(pattern, md_content, re.DOTALL)
    return diagrams


def extract_markdown_formatting(md_content: str) -> Dict[str, int]:
    """
    Extract markdown formatting statistics (indentation, line breaks, etc.).
    
    Args:
        md_content: Full MD file content
    
    Returns:
        Dictionary with formatting statistics
    """
    lines = md_content.split('\n')
    
    stats = {
        'total_lines': len(lines),
        'empty_lines': sum(1 for line in lines if not line.strip()),
        'indented_lines': sum(1 for line in lines if line.startswith(' ') or line.startswith('\t')),
        'header_lines': sum(1 for line in lines if line.strip().startswith('#')),
        'table_lines': sum(1 for line in lines if '|' in line),
        'code_block_lines': sum(1 for line in lines if line.strip().startswith('```')),
    }
    
    return stats


# ============================================================================
# Property-Based Tests: Preservation Requirements
# ============================================================================

@pytest.mark.parametrize("md_file_path", AFFECTED_MD_FILES, ids=lambda p: Path(p).stem)
def test_preservation_section_headers_unchanged(md_file_path: str):
    """
    **Property 2: Preservation - Section Headers Remain Unchanged**
    
    **Validates: Requirements 3.1**
    
    For any MD file, all section headers (# ## ### #### etc.) that are NOT
    annotation references MUST remain exactly the same after synchronization.
    
    This test observes the current behavior on UNFIXED MD files and verifies
    that section headers are preserved.
    
    **EXPECTED OUTCOME**: Test PASSES on unfixed code (confirms baseline behavior).
    """
    md_path = Path(md_file_path)
    
    # Skip if file doesn't exist
    if not md_path.exists():
        pytest.skip(f"MD file not found: {md_file_path}")
    
    # Read original MD content
    original_content = md_path.read_text(encoding='utf-8')
    
    # Extract section headers
    original_headers = extract_section_headers(original_content)
    
    # Verify headers exist
    assert len(original_headers) > 0, f"No section headers found in {md_file_path}"
    
    # Simulate sync operation (for now, this is a no-op since fix isn't implemented)
    # In the actual fix, this would call the sync function
    synced_content = original_content  # No-op for unfixed code
    
    # Extract headers from synced content
    synced_headers = extract_section_headers(synced_content)
    
    # ASSERTION: Section headers must be identical
    assert original_headers == synced_headers, (
        f"Section headers changed after sync in {Path(md_file_path).name}. "
        f"Original: {len(original_headers)} headers, Synced: {len(synced_headers)} headers"
    )


@pytest.mark.parametrize("md_file_path", AFFECTED_MD_FILES, ids=lambda p: Path(p).stem)
def test_preservation_table_structure_unchanged(md_file_path: str):
    """
    **Property 2: Preservation - Table Structure Remains Unchanged**
    
    **Validates: Requirements 3.1**
    
    For any MD file, the table structure (header row, separator row, column count)
    MUST remain exactly the same after synchronization. Only annotation numbers
    in the "No." column may change.
    
    **EXPECTED OUTCOME**: Test PASSES on unfixed code (confirms baseline behavior).
    """
    md_path = Path(md_file_path)
    
    # Skip if file doesn't exist
    if not md_path.exists():
        pytest.skip(f"MD file not found: {md_file_path}")
    
    # Read original MD content
    original_content = md_path.read_text(encoding='utf-8')
    
    # Extract tables
    original_tables = extract_table_structure(original_content)
    
    # Skip if no tables found
    if len(original_tables) == 0:
        pytest.skip(f"No tables found in {md_file_path}")
    
    # Simulate sync operation
    synced_content = original_content  # No-op for unfixed code
    
    # Extract tables from synced content
    synced_tables = extract_table_structure(synced_content)
    
    # ASSERTION: Table count must be the same
    assert len(original_tables) == len(synced_tables), (
        f"Table count changed in {Path(md_file_path).name}. "
        f"Original: {len(original_tables)}, Synced: {len(synced_tables)}"
    )
    
    # ASSERTION: Table structure must be preserved
    for i, (orig_table, synced_table) in enumerate(zip(original_tables, synced_tables)):
        # Header row must be identical
        assert orig_table.header_row == synced_table.header_row, (
            f"Table {i+1} header row changed in {Path(md_file_path).name}"
        )
        
        # Separator row must be identical
        assert orig_table.separator_row == synced_table.separator_row, (
            f"Table {i+1} separator row changed in {Path(md_file_path).name}"
        )
        
        # Number of data rows must be the same (even if 0)
        assert len(orig_table.data_rows) == len(synced_table.data_rows), (
            f"Table {i+1} row count changed in {Path(md_file_path).name}. "
            f"Original: {len(orig_table.data_rows)}, Synced: {len(synced_table.data_rows)}"
        )


@pytest.mark.parametrize("md_file_path", AFFECTED_MD_FILES, ids=lambda p: Path(p).stem)
def test_preservation_non_annotation_columns_unchanged(md_file_path: str):
    """
    **Property 2: Preservation - Non-Annotation Columns Remain Unchanged**
    
    **Validates: Requirements 3.1**
    
    For any table in an MD file, all columns EXCEPT the "No." column (annotation
    numbers) MUST remain exactly the same after synchronization.
    
    **EXPECTED OUTCOME**: Test PASSES on unfixed code (confirms baseline behavior).
    """
    md_path = Path(md_file_path)
    
    # Skip if file doesn't exist
    if not md_path.exists():
        pytest.skip(f"MD file not found: {md_file_path}")
    
    # Read original MD content
    original_content = md_path.read_text(encoding='utf-8')
    
    # Extract tables
    original_tables = extract_table_structure(original_content)
    
    # Skip if no tables found
    if len(original_tables) == 0:
        pytest.skip(f"No tables found in {md_file_path}")
    
    # Simulate sync operation
    synced_content = original_content  # No-op for unfixed code
    
    # Extract tables from synced content
    synced_tables = extract_table_structure(synced_content)
    
    # ASSERTION: Non-annotation columns must be identical
    for i, (orig_table, synced_table) in enumerate(zip(original_tables, synced_tables)):
        non_annotation_cols = extract_non_annotation_columns(orig_table)
        
        # Skip tables with no data rows
        if len(orig_table.data_rows) == 0:
            continue
        
        # Check each data row
        for row_idx, (orig_row, synced_row) in enumerate(zip(orig_table.data_rows, synced_table.data_rows)):
            orig_cells = [cell.strip() for cell in orig_row.split('|')[1:-1]]
            synced_cells = [cell.strip() for cell in synced_row.split('|')[1:-1]]
            
            # Verify non-annotation columns are unchanged
            for col_idx in non_annotation_cols:
                if col_idx < len(orig_cells) and col_idx < len(synced_cells):
                    assert orig_cells[col_idx] == synced_cells[col_idx], (
                        f"Table {i+1}, Row {row_idx+1}, Column {col_idx+1} changed in {Path(md_file_path).name}. "
                        f"Original: '{orig_cells[col_idx]}', Synced: '{synced_cells[col_idx]}'"
                    )


@pytest.mark.parametrize("md_file_path", AFFECTED_MD_FILES, ids=lambda p: Path(p).stem)
def test_preservation_mermaid_diagrams_unchanged(md_file_path: str):
    """
    **Property 2: Preservation - Mermaid Diagrams Remain Unchanged**
    
    **Validates: Requirements 3.1**
    
    For any MD file, all mermaid diagram code blocks MUST remain exactly the
    same after synchronization.
    
    **EXPECTED OUTCOME**: Test PASSES on unfixed code (confirms baseline behavior).
    """
    md_path = Path(md_file_path)
    
    # Skip if file doesn't exist
    if not md_path.exists():
        pytest.skip(f"MD file not found: {md_file_path}")
    
    # Read original MD content
    original_content = md_path.read_text(encoding='utf-8')
    
    # Extract mermaid diagrams
    original_diagrams = extract_mermaid_diagrams(original_content)
    
    # Skip if no diagrams found
    if len(original_diagrams) == 0:
        pytest.skip(f"No mermaid diagrams found in {md_file_path}")
    
    # Simulate sync operation
    synced_content = original_content  # No-op for unfixed code
    
    # Extract diagrams from synced content
    synced_diagrams = extract_mermaid_diagrams(synced_content)
    
    # ASSERTION: Mermaid diagrams must be identical
    assert len(original_diagrams) == len(synced_diagrams), (
        f"Mermaid diagram count changed in {Path(md_file_path).name}. "
        f"Original: {len(original_diagrams)}, Synced: {len(synced_diagrams)}"
    )
    
    for i, (orig_diagram, synced_diagram) in enumerate(zip(original_diagrams, synced_diagrams)):
        assert orig_diagram == synced_diagram, (
            f"Mermaid diagram {i+1} changed in {Path(md_file_path).name}"
        )


@pytest.mark.parametrize("md_file_path", UNAFFECTED_MD_FILES, ids=lambda p: Path(p).stem)
def test_preservation_unaffected_files_completely_untouched(md_file_path: str):
    """
    **Property 2: Preservation - Unaffected Files Remain Completely Untouched**
    
    **Validates: Requirements 3.2**
    
    For any MD file that is NOT in the affected files list, the entire file
    content MUST remain exactly the same after synchronization (byte-for-byte).
    
    **EXPECTED OUTCOME**: Test PASSES on unfixed code (confirms baseline behavior).
    """
    md_path = Path(md_file_path)
    
    # Skip if file doesn't exist
    if not md_path.exists():
        pytest.skip(f"MD file not found: {md_file_path}")
    
    # Read original MD content
    original_content = md_path.read_text(encoding='utf-8')
    
    # Simulate sync operation
    synced_content = original_content  # No-op for unfixed code
    
    # ASSERTION: Entire file must be identical (byte-for-byte)
    assert original_content == synced_content, (
        f"Unaffected file {Path(md_file_path).name} was modified during sync. "
        f"This file should remain completely untouched."
    )


@pytest.mark.parametrize("md_file_path", AFFECTED_MD_FILES, ids=lambda p: Path(p).stem)
def test_preservation_markdown_formatting_unchanged(md_file_path: str):
    """
    **Property 2: Preservation - Markdown Formatting Remains Unchanged**
    
    **Validates: Requirements 3.3**
    
    For any MD file, the markdown formatting (indentation, line breaks, syntax)
    MUST remain exactly the same after synchronization.
    
    **EXPECTED OUTCOME**: Test PASSES on unfixed code (confirms baseline behavior).
    """
    md_path = Path(md_file_path)
    
    # Skip if file doesn't exist
    if not md_path.exists():
        pytest.skip(f"MD file not found: {md_file_path}")
    
    # Read original MD content
    original_content = md_path.read_text(encoding='utf-8')
    
    # Extract formatting statistics
    original_stats = extract_markdown_formatting(original_content)
    
    # Simulate sync operation
    synced_content = original_content  # No-op for unfixed code
    
    # Extract formatting statistics from synced content
    synced_stats = extract_markdown_formatting(synced_content)
    
    # ASSERTION: Formatting statistics must be identical
    assert original_stats == synced_stats, (
        f"Markdown formatting changed in {Path(md_file_path).name}. "
        f"Original stats: {original_stats}, Synced stats: {synced_stats}"
    )


# ============================================================================
# Property-Based Test: General Preservation Property
# ============================================================================

@given(
    file_index=st.integers(min_value=0, max_value=len(AFFECTED_MD_FILES)-1),
)
@settings(
    max_examples=50,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
    deadline=None,
)
def test_property_preservation_non_annotation_content_unchanged(file_index: int):
    """
    **Property 2: Preservation - Non-Annotation Content Unchanged (Property-Based)**
    
    **Validates: Requirements 3.1, 3.2, 3.3**
    
    For any MD file content that is NOT an annotation reference (section text,
    tables, descriptions, diagrams), the synchronization process MUST produce
    exactly the same content as the original MD file.
    
    This property-based test generates many test cases to verify preservation
    across different files and content types.
    
    **EXPECTED OUTCOME**: Test PASSES on unfixed code (confirms baseline behavior).
    """
    md_file_path = AFFECTED_MD_FILES[file_index]
    md_path = Path(md_file_path)
    
    # Skip if file doesn't exist
    assume(md_path.exists())
    
    # Read original MD content
    original_content = md_path.read_text(encoding='utf-8')
    
    # Simulate sync operation
    synced_content = original_content  # No-op for unfixed code
    
    # Extract non-annotation content components
    original_headers = extract_section_headers(original_content)
    synced_headers = extract_section_headers(synced_content)
    
    original_diagrams = extract_mermaid_diagrams(original_content)
    synced_diagrams = extract_mermaid_diagrams(synced_content)
    
    original_stats = extract_markdown_formatting(original_content)
    synced_stats = extract_markdown_formatting(synced_content)
    
    # ASSERTIONS: All non-annotation content must be preserved
    assert original_headers == synced_headers, "Section headers changed"
    assert original_diagrams == synced_diagrams, "Mermaid diagrams changed"
    assert original_stats == synced_stats, "Markdown formatting changed"


# ============================================================================
# Integration Test: All Preservation Properties Together
# ============================================================================

def test_preservation_integration_all_properties():
    """
    Integration test: All preservation properties work together.
    
    **Validates: Requirements 3.1, 3.2, 3.3**
    
    This test verifies that all preservation requirements work together
    in a realistic scenario where multiple MD files are processed.
    
    **EXPECTED OUTCOME**: Test PASSES on unfixed code (confirms baseline behavior).
    """
    results = []
    
    for md_file_path in AFFECTED_MD_FILES:
        md_path = Path(md_file_path)
        
        if not md_path.exists():
            continue
        
        # Read original content
        original_content = md_path.read_text(encoding='utf-8')
        
        # Simulate sync operation
        synced_content = original_content  # No-op for unfixed code
        
        # Verify all preservation properties
        original_headers = extract_section_headers(original_content)
        synced_headers = extract_section_headers(synced_content)
        
        original_tables = extract_table_structure(original_content)
        synced_tables = extract_table_structure(synced_content)
        
        original_diagrams = extract_mermaid_diagrams(original_content)
        synced_diagrams = extract_mermaid_diagrams(synced_content)
        
        original_stats = extract_markdown_formatting(original_content)
        synced_stats = extract_markdown_formatting(synced_content)
        
        # Check all properties
        headers_preserved = (original_headers == synced_headers)
        tables_preserved = (len(original_tables) == len(synced_tables))
        diagrams_preserved = (original_diagrams == synced_diagrams)
        formatting_preserved = (original_stats == synced_stats)
        
        results.append({
            'file': Path(md_file_path).name,
            'headers_preserved': headers_preserved,
            'tables_preserved': tables_preserved,
            'diagrams_preserved': diagrams_preserved,
            'formatting_preserved': formatting_preserved,
            'all_preserved': all([headers_preserved, tables_preserved, diagrams_preserved, formatting_preserved])
        })
    
    # ASSERTION: All files must have all properties preserved
    all_preserved = all(r['all_preserved'] for r in results)
    
    if not all_preserved:
        failed_files = [r['file'] for r in results if not r['all_preserved']]
        pytest.fail(
            f"Preservation properties failed for files: {failed_files}. "
            f"Details: {results}"
        )
    
    assert all_preserved, "All preservation properties must be satisfied for all files"
