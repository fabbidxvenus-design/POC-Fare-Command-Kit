import sys
sys.path.insert(0, '.')
from capturer.md_section_reader import MDSectionReader
from pathlib import Path

reader = MDSectionReader()
for md in sorted(Path('design-specs').glob('*.md')):
    plans = reader.read(md)
    steps = reader.infer_setup_flow(plans)
    screen = md.stem.split('-')[0]
    sections = [p.name for p in plans if p.index > 0]
    print(f"{screen}:")
    print(f"  sections: {sections}")
    print(f"  auto steps ({len(steps)}):")
    for s in steps:
        desc = s.get('description', s.get('action', ''))
        print(f"    - {desc}")
    print()
