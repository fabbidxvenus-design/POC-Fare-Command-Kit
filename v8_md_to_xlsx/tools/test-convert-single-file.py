#!/usr/bin/env python3
"""
Test conversion for a single MD file.
"""
import sys
from pathlib import Path

# Add parent directory to path to import conversion functions
sys.path.insert(0, str(Path(__file__).parent))

# Import conversion functions from main script
exec(open(Path(__file__).parent / 'convert-md-table-format.py', encoding='utf-8').read())

if __name__ == '__main__':
    # Test with TokuisakiMaster only (relative to script location)
    script_dir = Path(__file__).parent
    input_file = script_dir.parent / 'design-specs' / 'TokuisakiMaster-基本設計_v2.md'
    output_file = script_dir.parent / 'design-specs' / 'TokuisakiMaster-基本設計_v2_TEST.md'
    
    if not input_file.exists():
        print(f"❌ Input file not found: {input_file}")
        sys.exit(1)
    
    print("="*60)
    print("🧪 TEST MODE: Converting single file")
    print("="*60)
    print(f"\n📄 Input:  {input_file.name}")
    print(f"📄 Output: {output_file.name}")
    print(f"\n🔄 Starting conversion...\n")
    
    try:
        convert_md_file(str(input_file), str(output_file))
        
        print("\n" + "="*60)
        print("✅ TEST CONVERSION SUCCESSFUL!")
        print("="*60)
        
        # Show file sizes
        input_size = input_file.stat().st_size
        output_size = output_file.stat().st_size
        
        print(f"\n📊 File Statistics:")
        print(f"   Input:  {input_size:,} bytes")
        print(f"   Output: {output_size:,} bytes")
        print(f"   Diff:   {output_size - input_size:+,} bytes")
        
        print(f"\n📂 Output location:")
        print(f"   {output_file.absolute()}")
        
        print(f"\n💡 Next steps:")
        print(f"   1. Open the output file to review changes")
        print(f"   2. Check a few sample tables (sections 1.4.1, 1.4.2, 1.4.3)")
        print(f"   3. Verify:")
        print(f"      - Headers have 2 rows")
        print(f"      - 必須 column shows 検/登/訂/削 format")
        print(f"      - バリデーション merged into 備考")
        print(f"      - New columns added (グリッド, 小数桁, 初期値)")
        print(f"   4. If OK, run full batch conversion")
        
    except Exception as e:
        print(f"\n❌ ERROR during conversion:")
        print(f"   {type(e).__name__}: {e}")
        import traceback
        print(f"\n📋 Traceback:")
        traceback.print_exc()
        sys.exit(1)
