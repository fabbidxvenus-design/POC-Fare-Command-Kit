from __future__ import annotations

import argparse
import sys
from pathlib import Path

from renderer import render_html
from tools.command_surface import format_command_report


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="snapshot_workbook",
        description="Render HTML snapshots from a generated XLSX workbook.",
    )
    parser.add_argument("xlsx_path", type=Path, help="generated .xlsx workbook path")
    parser.add_argument("--out-dir", type=Path, required=True, help="output directory for HTML snapshots")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    if not args.xlsx_path.exists():
        print(f"ERROR: workbook not found: {args.xlsx_path}", file=sys.stderr)
        return 2
    if args.xlsx_path.suffix.lower() != ".xlsx":
        print(f"ERROR: workbook must be an .xlsx file: {args.xlsx_path}", file=sys.stderr)
        return 2

    paths = render_html(args.xlsx_path, args.out_dir)
    summary = [
        "/v8-xlsx:snapshot <xlsx> — Render HTML snapshots from a workbook.",
        f"Generated files: {len(paths)}",
        "Reuses the existing renderer module from renderer/html_snapshot.py.",
        "Stays separate from convert in v1.",
    ]
    print(
        format_command_report(
            status="success",
            artifacts=[str(args.out_dir), str(args.out_dir / 'index.html')],
            summary=summary,
            next_action="Open index.html to review the rendered sheets.",
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
