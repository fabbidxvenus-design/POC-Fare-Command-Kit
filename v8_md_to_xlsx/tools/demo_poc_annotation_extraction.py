"""Demonstration script for POC annotation extraction.

This script demonstrates the POC annotation extraction functionality
by processing POC screenshots and displaying the extracted metadata.

Usage:
    python -m tools.demo_poc_annotation_extraction
"""

from pathlib import Path
from capturer.poc_annotation_extractor import (
    POCAnnotationExtractor,
    extract_all_poc_annotations,
)


def demo_single_screenshot():
    """Demonstrate extraction from a single POC screenshot."""
    print("=" * 80)
    print("Demo 1: Extract from single POC screenshot")
    print("=" * 80)
    
    screenshot_path = Path("v8_md_to_xlsx/screens-v8/POC/DriverMaster/s1-141-search-area.png")
    
    if not screenshot_path.exists():
        print(f"Screenshot not found: {screenshot_path}")
        return
    
    extractor = POCAnnotationExtractor()
    metadata = extractor.extract_from_screenshot(screenshot_path)
    
    if metadata:
        print(f"\nScreenshot: {screenshot_path.name}")
        print(f"Section ID: {metadata.section_id}")
        print(f"Section Name: {metadata.section_name}")
        print(f"Annotations found: {len(metadata.annotations)}")
        
        if metadata.annotations:
            print("\nAnnotations:")
            for ann in metadata.annotations:
                print(f"  {ann.number}. {ann.element_name} at ({ann.x}, {ann.y})")
        else:
            print("\nNote: No annotations detected (image analysis not yet implemented)")
    else:
        print("Failed to extract metadata")
    
    print()


def demo_directory_extraction():
    """Demonstrate extraction from a directory of POC screenshots."""
    print("=" * 80)
    print("Demo 2: Extract from POC screenshot directory")
    print("=" * 80)
    
    poc_dir = Path("v8_md_to_xlsx/screens-v8/POC/DriverMaster")
    
    if not poc_dir.exists():
        print(f"Directory not found: {poc_dir}")
        return
    
    extractor = POCAnnotationExtractor()
    metadata_list = extractor.extract_from_directory(poc_dir)
    
    print(f"\nDirectory: {poc_dir.name}")
    print(f"Screenshots processed: {len(metadata_list)}")
    
    for metadata in metadata_list:
        print(f"\n  {metadata.screenshot_path.name}")
        print(f"    Section ID: {metadata.section_id}")
        print(f"    Section Name: {metadata.section_name}")
        print(f"    Annotations: {len(metadata.annotations)}")
    
    print()


def demo_all_screens_extraction():
    """Demonstrate extraction from all POC screen directories."""
    print("=" * 80)
    print("Demo 3: Extract from all POC screens")
    print("=" * 80)
    
    poc_root = Path("v8_md_to_xlsx/screens-v8/POC")
    
    if not poc_root.exists():
        print(f"POC root directory not found: {poc_root}")
        return
    
    all_metadata = extract_all_poc_annotations(poc_root)
    
    print(f"\nPOC Root: {poc_root}")
    print(f"Screens found: {len(all_metadata)}")
    
    for screen_name, metadata_list in sorted(all_metadata.items()):
        print(f"\n  {screen_name}:")
        print(f"    Screenshots: {len(metadata_list)}")
        
        section_ids = [m.section_id for m in metadata_list]
        print(f"    Sections: {', '.join(section_ids)}")
    
    print()


def demo_filename_parsing():
    """Demonstrate filename parsing functionality."""
    print("=" * 80)
    print("Demo 4: Filename parsing examples")
    print("=" * 80)
    
    from capturer.poc_annotation_extractor import POCFilenameParser
    
    test_filenames = [
        "s0-overview.png",
        "s1-141-search-area.png",
        "s2-142-data-grid.png",
        "s3-143-edit-form.png",
        "s4-2531-complex-section.png",
    ]
    
    parser = POCFilenameParser()
    
    print("\nFilename parsing examples:")
    for filename in test_filenames:
        result = parser.parse_filename(filename)
        if result:
            print(f"\n  {filename}")
            print(f"    Index: {result['index']}")
            print(f"    Section ID: {result['section_id']}")
            print(f"    Section Name: {result['section_name']}")
        else:
            print(f"\n  {filename} - INVALID")
    
    print()


def main():
    """Run all demonstrations."""
    print("\n")
    print("╔" + "═" * 78 + "╗")
    print("║" + " " * 20 + "POC Annotation Extraction Demo" + " " * 28 + "║")
    print("╚" + "═" * 78 + "╝")
    print()
    
    demo_filename_parsing()
    demo_single_screenshot()
    demo_directory_extraction()
    demo_all_screens_extraction()
    
    print("=" * 80)
    print("Demo complete!")
    print("=" * 80)
    print()
    print("Note: Image analysis for annotation detection is not yet implemented.")
    print("The extractor currently parses filenames and builds metadata structures,")
    print("but does not detect annotation markers in the actual images.")
    print()


if __name__ == "__main__":
    main()
