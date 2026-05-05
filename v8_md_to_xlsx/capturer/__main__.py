"""Standalone CLI for capturer package.

Usage:
    python -m capturer <md_path> [--app-dir PATH] [--out-dir PATH] [--force]
    python -m capturer --all [--app-dir PATH] [--out-dir PATH] [--force]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def _default_app_dir() -> Path:
    return Path(r"d:\scripts\.POC\frontend")


def _default_out_dir(md_path: Path) -> Path:
    stem = md_path.stem.split("-")[0]
    return Path("screens-v8") / "POC" / stem


def _run_single(md_path: Path, app_dir: Path, out_dir: Path, force: bool, no_annotate: bool) -> int:
    from capturer import capture_screen
    from capturer.exceptions import CaptureRunError

    screen = md_path.stem.split("-")[0]
    print(f"Capturing {screen}...")
    try:
        result = capture_screen(
            md_path=md_path,
            app_dir=app_dir,
            out_dir=out_dir,
            annotate=not no_annotate,
            force=force,
        )
        print(f"  Done: {result.success_count} succeeded, {result.failure_count} failed")
        return 0
    except CaptureRunError as e:
        print(f"  ERROR: {e}", file=sys.stderr)
        return 1


def main() -> int:
    ap = argparse.ArgumentParser(description="Auto-capture screenshots from MD design specs")
    ap.add_argument("md_path", nargs="?", type=Path, help="Path to MD design spec file")
    ap.add_argument("--all", action="store_true", help="Batch mode: capture all MD files in design-specs/")
    ap.add_argument("--app-dir", type=Path, default=_default_app_dir(), help="Frontend app directory (Vite)")
    ap.add_argument("--out-dir", type=Path, default=None, help="Output directory for screenshots")
    ap.add_argument("--force", action="store_true", help="Overwrite existing screenshots")
    ap.add_argument("--no-annotate", action="store_true", help="Skip annotation step")
    args = ap.parse_args()

    if args.all:
        specs_dir = Path("design-specs")
        md_files = sorted(specs_dir.glob("*.md")) if specs_dir.exists() else []
        if not md_files:
            print("No MD files found in design-specs/", file=sys.stderr)
            return 1
        total = len(md_files)
        for i, md_path in enumerate(md_files, start=1):
            screen = md_path.stem.split("-")[0]
            print(f"[{i}/{total}] Capturing {screen}...")
            out_dir = args.out_dir or _default_out_dir(md_path)
            rc = _run_single(md_path, args.app_dir, out_dir, args.force, args.no_annotate)
            if rc != 0:
                print(f"  FAILED: {screen}", file=sys.stderr)
        return 0

    if args.md_path is None:
        ap.print_help()
        return 1

    out_dir = args.out_dir or _default_out_dir(args.md_path)
    return _run_single(args.md_path, args.app_dir, out_dir, args.force, args.no_annotate)


if __name__ == "__main__":
    sys.exit(main())
