#!/usr/bin/env python3
"""Test script to run TokuisakiMaster capture with diagnostic logging."""

import logging
import sys
from pathlib import Path

# Set up logging to see diagnostic output
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s:%(name)s:%(message)s',
    stream=sys.stdout
)

# Add current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from capturer import capture_screen

def main():
    """Run TokuisakiMaster capture with diagnostic logging."""
    md_path = Path("design-specs/TokuisakiMaster-基本設計_v2.md")
    app_dir = Path(r"d:\scripts\.POC\frontend")
    out_dir = Path("screens-v8/POC/TokuisakiMaster")
    
    print("Starting TokuisakiMaster capture with diagnostic logging...")
    print(f"MD file: {md_path}")
    print(f"App dir: {app_dir}")
    print(f"Output dir: {out_dir}")
    print("=" * 80)
    
    try:
        result = capture_screen(
            md_path=md_path,
            app_dir=app_dir,
            out_dir=out_dir,
            annotate=True,
        )
        print("=" * 80)
        print(f"Capture completed successfully!")
        print(f"Output directory: {result.out_dir}")
        print(f"Screenshots captured: {len(result.screenshots)}")
        for screenshot in result.screenshots:
            print(f"  - {screenshot}")
        
    except Exception as e:
        print(f"ERROR: Capture failed: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())