#!/usr/bin/env python3
"""Batch capture script for all 6 screens with diagnostic logging."""

import logging
import sys
import time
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
    """Run batch capture for all 6 screens with diagnostic logging."""
    
    # Define all 6 screens
    screens = [
        "DriverMaster-基本設計_v2.md",
        "TokuisakiMaster-基本設計_v2.md", 
        "InvoiceRegistration-基本設計_v2.md",
        "InvoiceTableRegistration-基本設計_v2.md",
        "KeyboardInvoiceRegistration-基本設計_v2.md",
        "OkurijoHaisyaEdit-基本設計_v2.md"
    ]
    
    app_dir = Path(r"d:\scripts\.POC\frontend")
    base_out_dir = Path("screens-v8/POC")
    
    print("=" * 80)
    print("BATCH SCREEN CAPTURE - All 6 Screens")
    print("=" * 80)
    print(f"App directory: {app_dir}")
    print(f"Output base directory: {base_out_dir}")
    print(f"Screens to capture: {len(screens)}")
    for i, screen in enumerate(screens, 1):
        print(f"  {i}. {screen}")
    print("=" * 80)
    
    results = []
    total_start_time = time.time()
    
    for i, screen_file in enumerate(screens, 1):
        screen_name = screen_file.split("-")[0]  # Extract screen name
        md_path = Path("design-specs") / screen_file
        out_dir = base_out_dir / screen_name
        
        print(f"\n{'='*60}")
        print(f"CAPTURING SCREEN {i}/{len(screens)}: {screen_name}")
        print(f"{'='*60}")
        print(f"MD file: {md_path}")
        print(f"Output dir: {out_dir}")
        
        start_time = time.time()
        
        try:
            result = capture_screen(
                md_path=md_path,
                app_dir=app_dir,
                out_dir=out_dir,
                annotate=True,
            )
            
            elapsed = time.time() - start_time
            print(f"\n✅ SUCCESS: {screen_name} captured in {elapsed:.1f}s")
            print(f"   Output: {result.out_dir}")
            
            results.append({
                'screen': screen_name,
                'status': 'SUCCESS',
                'elapsed': elapsed,
                'out_dir': result.out_dir
            })
            
        except Exception as e:
            elapsed = time.time() - start_time
            print(f"\n❌ FAILED: {screen_name} failed after {elapsed:.1f}s")
            print(f"   Error: {e}")
            
            results.append({
                'screen': screen_name,
                'status': 'FAILED',
                'elapsed': elapsed,
                'error': str(e)
            })
            
            # Continue with next screen even if one fails
            continue
    
    # Summary
    total_elapsed = time.time() - total_start_time
    successful = [r for r in results if r['status'] == 'SUCCESS']
    failed = [r for r in results if r['status'] == 'FAILED']
    
    print(f"\n{'='*80}")
    print("BATCH CAPTURE SUMMARY")
    print(f"{'='*80}")
    print(f"Total time: {total_elapsed:.1f}s")
    print(f"Successful: {len(successful)}/{len(screens)}")
    print(f"Failed: {len(failed)}/{len(screens)}")
    
    if successful:
        print(f"\n✅ SUCCESSFUL CAPTURES:")
        for result in successful:
            print(f"   {result['screen']}: {result['elapsed']:.1f}s -> {result['out_dir']}")
    
    if failed:
        print(f"\n❌ FAILED CAPTURES:")
        for result in failed:
            print(f"   {result['screen']}: {result['error']}")
    
    print(f"\n{'='*80}")
    
    return 0 if len(failed) == 0 else 1

if __name__ == "__main__":
    sys.exit(main())