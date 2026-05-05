#!/usr/bin/env python3
"""Run the v6 pipeline on all 6 TDC POC screens — phase-10 smoke runner.

This is the acceptance runner per validated decision 2026-04-09:
all 6 screens must pass before v5 can be archived.

MVP note: as of phase-06 MVP, injector writes only 6/12 sheets, so
placeholder leaks will cause FAILED_MAX_ITERS. This runner still exercises
the full pipeline and produces HTML snapshots for human review.

Usage:
    python run_samples.py [--sample NAME] [--out OUT_DIR]
"""
from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

V8_ROOT = Path(__file__).resolve().parents[1]  # v8_md_to_xlsx/
DESIGN_SPECS = V8_ROOT / "design-specs"
DEFAULT_TEMPLATE = V8_ROOT / "docs-template/template.xlsx"
DEFAULT_OUT = V8_ROOT / "screens-v8-samples"

SAMPLES = [
    "DriverMaster",
    "TokuisakiMaster",
    "InvoiceRegistration",
    "InvoiceTableRegistration",
    "KeyboardInvoiceRegistration",
    "OkurijoHaisyaEdit",
]

# Ensure v8 package root is on sys.path
sys.path.insert(0, str(V8_ROOT))


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Run v6 pipeline on POC screens")
    ap.add_argument("--sample", type=str, default=None,
                    help="run only the named sample (default: all 6)")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--template", type=Path, default=DEFAULT_TEMPLATE)
    ap.add_argument("--skip-html", action="store_true",
                    help="skip HTML snapshot rendering")
    ap.add_argument("--auto-capture", action="store_true",
                    help="auto-capture screenshots before generating XLSX")
    ap.add_argument("--app-dir", type=Path, default=Path(r"d:\scripts\.POC\frontend"),
                    help="frontend app directory (Vite) for --auto-capture")
    return ap.parse_args()


def run_one(name: str, template: Path, out_dir: Path, skip_html: bool, auto_capture: bool = False, app_dir: Path = None) -> dict:
    """Run the pipeline on one sample. Returns summary dict."""
    from renderer import render_html
    from rri import run_pipeline, RRIConfig

    md_path = DESIGN_SPECS / f"{name}-基本設計_v2.md"
    if not md_path.exists():
        return {"name": name, "status": "MISSING_MD", "md_path": str(md_path)}

    sample_dir = out_dir / name
    sample_dir.mkdir(parents=True, exist_ok=True)
    xlsx_path = sample_dir / "output.xlsx"
    html_dir = sample_dir / "html"
    log_dir = sample_dir / "rri-logs"

    # Screen directory with S*.png screenshots (v8 captures)
    screen_dir = V8_ROOT / f"screens-v8/POC/{name}"
    
    # Auto-capture screenshots if requested
    if auto_capture:
        from capturer import capture_screen
        from capturer.exceptions import CaptureRunError
        
        print(f"  [auto-capture] Capturing screenshots for {name}...")
        try:
            capture_result = capture_screen(
                md_path=md_path,
                app_dir=app_dir,
                out_dir=screen_dir,
                annotate=True,
                force=True,
            )
            print(f"  [auto-capture] Done: {capture_result.success_count} succeeded, {capture_result.failure_count} failed")
        except CaptureRunError as e:
            print(f"  [auto-capture] ERROR: {e}")
            return {"name": name, "status": "CAPTURE_FAILED", "error": str(e)}
    
    if not screen_dir.exists():
        screen_dir = None

    config = RRIConfig(
        max_iterations=3,
        reviewer_provider="none",
        iteration_log_dir=log_dir,
    )

    print(f"\n─── {name} ───")
    result = run_pipeline(
        md_path=md_path,
        template_path=template,
        output_path=xlsx_path,
        config=config,
        screen_dir=screen_dir,
    )
    print(f"  status: {result.status} (iter={result.iter_count})")
    if result.final_error_count:
        print(f"  errors: {result.final_error_count}")

    summary: dict = {
        "name": name,
        "status": result.status,
        "iterations": result.iter_count,
        "errors": result.final_error_count,
        "xlsx_path": str(xlsx_path) if xlsx_path.exists() else None,
    }

    if not skip_html and xlsx_path.exists():
        html_paths = render_html(xlsx_path, html_dir)
        summary["html_index"] = str(html_dir / "index.html")
        print(f"  html:   {len(html_paths)} files")

    return summary


def main() -> int:
    args = parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    targets = [args.sample] if args.sample else SAMPLES
    summaries: list[dict] = []
    for name in targets:
        summary = run_one(name, args.template, args.out, args.skip_html, args.auto_capture, args.app_dir)
        summaries.append(summary)

    print("\n=== SAMPLE RUNNER SUMMARY ===")
    for s in summaries:
        mark = "✓" if s["status"] == "SUCCESS" else "✗"
        print(f"  {mark} {s['name']:<30} {s['status']:<18} "
              f"(iter={s.get('iterations', '-')})")

    success_count = sum(1 for s in summaries if s["status"] == "SUCCESS")
    print(f"\nSUCCESS: {success_count}/{len(summaries)}")
    if success_count < len(summaries):
        print("\nFailed samples: check rri-logs/iter_NN.json under each "
              "sample dir for detailed validation + injection error traces.")
    return 0 if success_count == len(summaries) else 1


if __name__ == "__main__":
    sys.exit(main())
