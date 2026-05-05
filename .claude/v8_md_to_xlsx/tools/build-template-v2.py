#!/usr/bin/env python3
"""Upgrade template.xlsx: scrub sample data → 3 placeholder rows, add 4 extended
sheets, register Named Ranges, remove embedded images.

Entry-point script (kebab-case per project convention). Library modules live
alongside as snake_case files so they can be imported.

Usage:
    python3 build-template-v2.py [--template PATH] [--spec PATH] [--dry-run]

Exits non-zero on any assertion failure (no CF tolerance, NR unresolved, etc.).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

from openpyxl import load_workbook

V8_ROOT = Path(__file__).resolve().parents[3]  # v8_md_to_xlsx/
TOOLS_DIR = Path(__file__).resolve().parent
DEFAULT_TEMPLATE = V8_ROOT / "docs-template/template.xlsx"
DEFAULT_SPEC = TOOLS_DIR / "named-ranges-spec.yaml"
AUDIT_OUTPUT = TOOLS_DIR / "template-audit-v1.json"


def _import_local(module_name: str):
    """Load a snake_case sibling module via importlib (bypass kebab dir-name issues)."""
    path = TOOLS_DIR / f"{module_name}.py"
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = mod
    spec.loader.exec_module(mod)
    return mod


audit_mod = _import_local("template_audit")
scrubber_mod = _import_local("placeholder_scrubber")
ext_builder_mod = _import_local("extended_sheet_builder")
nr_registrar_mod = _import_local("named_range_registrar")


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Upgrade template.xlsx to v6 schema")
    ap.add_argument("--template", type=Path, default=DEFAULT_TEMPLATE)
    ap.add_argument("--spec", type=Path, default=DEFAULT_SPEC)
    ap.add_argument("--dry-run", action="store_true",
                    help="Run all steps but do not write output")
    return ap.parse_args()


def remove_all_images(wb) -> int:
    """Strip embedded images from all sheets — will be re-injected at runtime."""
    removed = 0
    for ws in wb.worksheets:
        if hasattr(ws, "_images") and ws._images:
            removed += len(ws._images)
            ws._images.clear()
    return removed


def main() -> int:
    args = parse_args()
    template_path: Path = args.template
    spec_path: Path = args.spec

    print(f"[v6-template] template: {template_path}")
    print(f"[v6-template] spec:     {spec_path}")
    if not template_path.exists():
        print(f"FATAL: template not found: {template_path}", file=sys.stderr)
        return 2
    if not spec_path.exists():
        print(f"FATAL: spec not found: {spec_path}", file=sys.stderr)
        return 2

    # 1. Pre-audit
    print("[v6-template] step 1: pre-audit")
    pre_audit = audit_mod.audit_path(template_path)
    AUDIT_OUTPUT.write_text(json.dumps(pre_audit.to_dict(), ensure_ascii=False, indent=2))
    print(f"  - sheets: {len(pre_audit.sheets)}")
    print(f"  - merges: {pre_audit.total_merges}")
    print(f"  - images: {pre_audit.total_images}")
    print(f"  - cf rules: {pre_audit.total_cf}")
    print(f"  - defined names: {len(pre_audit.defined_names)}")

    # 2. Assert no CF (safety — CF corrupts on load/save)
    audit_mod.assert_no_cf(pre_audit)
    print("[v6-template] step 2: no CF rules ✓")

    # 3. Load for mutation
    print("[v6-template] step 3: loading workbook for mutation")
    wb = load_workbook(template_path, keep_vba=False)

    # 4. Remove images (will be re-injected)
    removed = remove_all_images(wb)
    print(f"[v6-template] step 4: removed {removed} embedded images")

    # 5. Scrub existing data sheets → 3 placeholder rows
    scrubbed = scrubber_mod.scrub_all_data_sheets(wb)
    print(f"[v6-template] step 5: scrubbed {len(scrubbed)} sheets: {scrubbed}")

    # 6. Extended sheets removed in v3.0 (v7.1 reference has only 8 core sheets)
    print("[v6-template] step 6: extended sheets skipped (v3.0 = 8-sheet format)")

    # 7. Register Named Ranges from YAML spec
    spec = nr_registrar_mod.load_spec(spec_path)
    registered = nr_registrar_mod.register_all(wb, spec)
    print(f"[v6-template] step 7: registered {len(registered)} Named Ranges")

    # 8. Verify all NRs resolve
    unresolved = nr_registrar_mod.verify_all_resolve(wb, spec)
    if unresolved:
        print(f"FATAL: {len(unresolved)} Named Ranges do not resolve: {unresolved}",
              file=sys.stderr)
        return 3
    print("[v6-template] step 8: all Named Ranges resolve ✓")

    # 9. Save (unless --dry-run)
    if args.dry_run:
        print("[v6-template] DRY RUN — skipping save")
        return 0
    print(f"[v6-template] step 9: saving to {template_path}")
    wb.save(template_path)

    # 10. Post-audit verification
    post_audit = audit_mod.audit_path(template_path)
    print("[v6-template] step 10: post-audit:")
    print(f"  - sheets: {len(post_audit.sheets)} (expected: 8)")
    print(f"  - merges: {post_audit.total_merges} (was {pre_audit.total_merges})")
    print(f"  - images: {post_audit.total_images} (should be 0)")
    print(f"  - defined names: {len(post_audit.defined_names)} "
          f"(expected ≥ {len(spec)})")

    if len(post_audit.sheets) != 8:
        print(f"FATAL: expected 8 sheets, got {len(post_audit.sheets)}", file=sys.stderr)
        return 4
    if post_audit.total_images != 0:
        print(f"WARN: {post_audit.total_images} images remain — should be 0", file=sys.stderr)

    print("[v6-template] ✓ DONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
