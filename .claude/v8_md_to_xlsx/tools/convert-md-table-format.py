#!/usr/bin/env python3
"""
Convert TokuisakiMaster MD table format from old to new Excel-compatible format.

Conversion Rules:
- Q1: 必須 split - 検索条件エリア: O → O/-/-/-, 編集フォーム: O → -/O/O/-
- Q2: バリデーション merge - Separate line format
- Q3: Empty values - Use "-"
- Q4: 参照DB - Keep full text with conditions
- Q5: Header - Use 2-row header like Excel
"""
import re
from typing import List, Dict, Tuple


def parse_md_table(lines: List[str]) -> Tuple[List[str], List[Dict[str, str]]]:
    """Parse markdown table into headers and rows."""
    if not lines or len(lines) < 3:
        return [], []
    
    # Parse header
    header_line = lines[0].strip()
    headers = [h.strip() for h in header_line.split('|')[1:-1]]
    
    # Parse data rows (skip separator line)
    rows = []
    for line in lines[2:]:
        line = line.strip()
        if not line or line.startswith('####'):
            break
        cells = [c.strip() for c in line.split('|')[1:-1]]
        if len(cells) == len(headers):
            row_dict = dict(zip(headers, cells))
            rows.append(row_dict)
    
    return headers, rows


def determine_required_format(section_name: str, required_value: str) -> str:
    """
    Convert 必須 value based on section.
    
    Q1 Logic:
    - 検索条件エリア: O → O/-/-/-
    - 編集フォーム: O → -/O/O/-
    - 一覧グリッド: always -/-/-/-
    """
    if not required_value or required_value == '-':
        return '-/-/-/-'
    
    # Normalize required mark
    is_required = required_value in ('O', '○', '〇', '✓', 'yes', 'Y', 'Yes')
    
    if '検索' in section_name:
        return 'O/-/-/-' if is_required else '-/-/-/-'
    elif '編集' in section_name:
        return '-/O/O/-' if is_required else '-/-/-/-'
    else:  # 一覧グリッド
        return '-/-/-/-'


def merge_validation_to_remarks(remarks: str, validation: str) -> str:
    """
    Merge validation into remarks with separate line format (Q2: Option B).
    """
    if not validation or validation == '-':
        return remarks or '-'
    
    if not remarks or remarks == '-':
        return f"バリデーション: {validation}"
    
    return f"{remarks}\nバリデーション: {validation}"


def convert_row(old_row: Dict[str, str], section_name: str) -> Dict[str, str]:
    """Convert a single row from old format to new format."""
    
    # Extract validation and merge to remarks
    validation = old_row.get('バリデーション', '')
    remarks = old_row.get('備考', '')
    merged_remarks = merge_validation_to_remarks(remarks, validation)
    
    # Determine required format based on section
    required_old = old_row.get('必須', '')
    required_new = determine_required_format(section_name, required_old)
    
    # Build new row
    new_row = {
        'No.': old_row.get('No.', '-'),
        '画面項目名': old_row.get('項目名', '-'),
        'グリッド': '-',  # Always "-" (Q3)
        'データベース': old_row.get('参照DB', '-'),  # Keep full text (Q4)
        'データベース項目': old_row.get('bind_field', '-'),
        '種別': old_row.get('種別', '-'),
        '型': old_row.get('データ型', '-'),
        '桁数': old_row.get('最大文字数', '-'),
        '小数桁': '-',  # Always "-" (Q3)
        '必須': required_new,
        'I/O': old_row.get('入出力', '-'),
        '初期値': '-',  # Always "-" (Q3)
        '表示フォーマット': old_row.get('表示形式', '-'),
        '備考': merged_remarks,
    }
    
    return new_row


def format_md_table(headers: List[str], rows: List[Dict[str, str]]) -> str:
    """Format rows into markdown table with 2-row header (Q5: Option A)."""
    
    # Header row 1: Column names
    header1 = '| ' + ' | '.join(headers) + ' |'
    
    # Header row 2: Sub-headers (only for 必須 column)
    subheaders = []
    for h in headers:
        if h == '必須':
            subheaders.append('検/登/訂/削')
        else:
            subheaders.append('')
    header2 = '| ' + ' | '.join(subheaders) + ' |'
    
    # Separator
    separator = '| ' + ' | '.join(['---'] * len(headers)) + ' |'
    
    # Data rows
    data_lines = []
    for row in rows:
        cells = [row.get(h, '-') for h in headers]
        data_lines.append('| ' + ' | '.join(cells) + ' |')
    
    return '\n'.join([header1, header2, separator] + data_lines)


def convert_section(section_text: str, section_name: str) -> str:
    """Convert a single section's table."""
    lines = section_text.strip().split('\n')
    
    # Find table start
    table_start = -1
    for i, line in enumerate(lines):
        if line.strip().startswith('|') and 'No.' in line:
            table_start = i
            break
    
    if table_start == -1:
        return section_text  # No table found
    
    # Extract table lines
    table_lines = []
    for i in range(table_start, len(lines)):
        if lines[i].strip().startswith('|'):
            table_lines.append(lines[i])
        elif table_lines:  # End of table
            break
    
    # Parse old table
    old_headers, old_rows = parse_md_table(table_lines)
    
    if not old_rows:
        return section_text  # Empty table
    
    # Convert rows
    new_headers = [
        'No.', '画面項目名', 'グリッド', 'データベース', 'データベース項目',
        '種別', '型', '桁数', '小数桁', '必須', 'I/O', '初期値',
        '表示フォーマット', '備考'
    ]
    new_rows = [convert_row(row, section_name) for row in old_rows]
    
    # Format new table
    new_table = format_md_table(new_headers, new_rows)
    
    # Replace old table with new table
    before_table = '\n'.join(lines[:table_start])
    after_table_start = table_start + len(table_lines)
    after_table = '\n'.join(lines[after_table_start:]) if after_table_start < len(lines) else ''
    
    result = before_table + '\n' + new_table
    if after_table:
        result += '\n' + after_table
    
    return result


def convert_md_file(input_path: str, output_path: str):
    """Convert entire MD file."""
    with open(input_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Split by sections
    sections = re.split(r'(####\s+\d+\.\d+\.\d+\s+[^\n]+)', content)
    
    converted_sections = []
    for i, section in enumerate(sections):
        if section.startswith('####'):
            # This is a section header
            converted_sections.append(section)
            # Extract section name
            section_name = section.strip()
        elif i > 0 and sections[i-1].startswith('####'):
            # This is section content following a header
            section_name = sections[i-1].strip()
            converted = convert_section(section, section_name)
            converted_sections.append(converted)
        else:
            # Other content (before first section)
            converted_sections.append(section)
    
    # Write output
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(''.join(converted_sections))
    
    print(f"✅ Conversion complete: {output_path}")


if __name__ == '__main__':
    import sys
    from pathlib import Path
    
    # Get all MD files in design-specs folder (relative to script location)
    script_dir = Path(__file__).parent
    design_specs_dir = script_dir.parent / 'design-specs'
    md_files = list(design_specs_dir.glob('*-基本設計_v2.md'))
    
    if not md_files:
        print(f"❌ No MD files found in {design_specs_dir}")
        sys.exit(1)
    
    print(f"📁 Found {len(md_files)} MD files to convert:\n")
    for f in md_files:
        print(f"  - {f.name}")
    
    # Ask for confirmation
    print("\n⚠️  This will create new files with '_new_format' suffix.")
    print("   Original files will NOT be modified.")
    response = input("\n🔄 Proceed with conversion? (y/n): ").strip().lower()
    
    if response != 'y':
        print("❌ Conversion cancelled.")
        sys.exit(0)
    
    # Convert all files
    print("\n" + "="*60)
    success_count = 0
    error_count = 0
    
    for input_file in md_files:
        try:
            # Generate output filename
            output_file = input_file.parent / input_file.name.replace(
                '-基本設計_v2.md', 
                '-基本設計_v2_new_format.md'
            )
            
            print(f"\n🔄 Converting: {input_file.name}")
            convert_md_file(str(input_file), str(output_file))
            success_count += 1
            
        except Exception as e:
            print(f"❌ Error converting {input_file.name}: {e}")
            error_count += 1
    
    # Summary
    print("\n" + "="*60)
    print(f"\n✅ Conversion Complete!")
    print(f"   Success: {success_count} files")
    print(f"   Errors:  {error_count} files")
    
    print("\n📋 Conversion Rules Applied:")
    print("  - 項目ID column: REMOVED")
    print("  - グリッド column: ADDED (always '-')")
    print("  - 小数桁 column: ADDED (always '-')")
    print("  - 初期値 column: ADDED (always '-')")
    print("  - 必須 format: SPLIT to 検/登/訂/削")
    print("    * 検索条件エリア: O → O/-/-/-")
    print("    * 編集フォーム: O → -/O/O/-")
    print("    * 一覧グリッド: always -/-/-/-")
    print("  - バリデーション: MERGED to 備考 (separate line)")
    print("  - Header: 2-row format with sub-headers")
    
    print(f"\n📂 Output files location:")
    print(f"   {design_specs_dir.absolute()}")
    print("   Files: *_new_format.md")
