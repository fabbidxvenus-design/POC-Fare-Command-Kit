"""CLI entry point for v6_md_to_xlsx.

Usage:
    python -m v6_md_to_xlsx <md_path> [--template PATH] [--out PATH]
                                      [--html OUTDIR] [--max-iter N]
                                      [--reviewer none|claude-subagent]
                                      [--verbose]
"""
from __future__ import annotations

import argparse
import sys
import io
from pathlib import Path

# Ensure stdout/stderr can handle Unicode (e.g. Japanese filenames) on Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

V8_ROOT = Path(__file__).resolve().parent  # v8_md_to_xlsx/
_DEFAULT_TEMPLATE = V8_ROOT / "docs-template" / "template.xlsx"
_DEFAULT_OUT = Path.cwd() / "out.xlsx"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        prog="v6_md_to_xlsx",
        description="TDC screen design doc generator (MD → XLSX). v6 SDD+TDD+RRI rebuild.",
    )
    ap.add_argument("md_path", type=Path, help="input .md file")
    ap.add_argument("--template", type=Path, default=_DEFAULT_TEMPLATE,
                    help="template.xlsx path")
    ap.add_argument("--out", type=Path, default=_DEFAULT_OUT,
                    help="output .xlsx path")
    ap.add_argument("--html", type=Path, default=None,
                    help="optional HTML snapshot dir")
    ap.add_argument("--max-iter", type=int, default=3,
                    help="RRI hard cap (default: 3)")
    ap.add_argument("--reviewer", choices=["none", "claude-subagent"],
                    default="none",
                    help="RRI reviewer provider (default: none = stub)")
    ap.add_argument("--screen-dir", type=Path, default=None,
                    help="directory containing S*.png screenshots for 画面レイアウト")
    ap.add_argument("--auto-capture", action="store_true",
                    help="auto-capture screenshots instead of using static images")
    ap.add_argument("--app-dir", type=Path, default=Path(r"d:\scripts\.POC\frontend"),
                    help="frontend app directory (Vite) for --auto-capture")
    ap.add_argument("--capture-only", action="store_true",
                    help="capture screenshots only, do not generate XLSX")
    ap.add_argument("--no-annotate", action="store_true",
                    help="skip annotation step when using --auto-capture")
    ap.add_argument("--verbose", "-v", action="store_true")
    return ap.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """CLI main. Returns exit code: 0 on SUCCESS, non-zero on failure."""
    args = parse_args(argv)

    if not args.md_path.exists():
        print(f"ERROR: MD file not found: {args.md_path}", file=sys.stderr)
        return 2
    if not args.template.exists():
        print(f"ERROR: template not found: {args.template}", file=sys.stderr)
        return 2

    # --auto-capture: capture screenshots before generating XLSX
    if args.auto_capture:
        try:
            import playwright  # noqa: F401
        except ImportError:
            print("ERROR: Playwright is not installed.", file=sys.stderr)
            print("  pip install playwright && playwright install chromium", file=sys.stderr)
            return 1

        from capturer import capture_screen
        from capturer.exceptions import CaptureRunError

        screen_name = args.md_path.stem.split("-")[0]
        auto_out_dir = args.out.parent / "screens"
        try:
            result = capture_screen(
                md_path=args.md_path,
                app_dir=args.app_dir,
                out_dir=auto_out_dir,
                annotate=not args.no_annotate,
            )
        except CaptureRunError as e:
            print(f"ERROR: capture failed: {e}", file=sys.stderr)
            return 1

        # --auto-capture overrides --screen-dir
        args.screen_dir = result.out_dir

        if args.capture_only:
            return 0

    from rri import run_pipeline, RRIConfig

    config = RRIConfig(
        max_iterations=args.max_iter,
        reviewer_provider=args.reviewer,
    )

    print(f"v6_md_to_xlsx: {args.md_path.name}")
    print(f"  template: {args.template}")
    print(f"  output:   {args.out}")
    print(f"  config:   max_iter={args.max_iter}, reviewer={args.reviewer}")

    result = run_pipeline(
        md_path=args.md_path,
        template_path=args.template,
        output_path=args.out,
        config=config,
        screen_dir=args.screen_dir,
    )

    print()
    print(f"Status:      {result.status}")
    print(f"Iterations:  {result.iter_count}/{args.max_iter}")
    if result.final_error_count:
        print(f"Final errors: {result.final_error_count}")
    if result.final_warning_count:
        print(f"Final warns:  {result.final_warning_count}")

    if args.verbose:
        for it in result.iterations:
            print(f"  iter {it.iter_index} {it.stage}: {it.issue_count} issues")
            if it.repair_explanation:
                print(f"    → {it.repair_explanation[:100]}")

    # Optional HTML snapshot
    if args.html and result.output_path and result.output_path.exists():
        from renderer import render_html
        paths = render_html(result.output_path, args.html)
        print(f"\nHTML snapshots: {len(paths)} files in {args.html}")

    return 0 if result.succeeded else 1


if __name__ == "__main__":
    sys.exit(main())
