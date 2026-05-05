from __future__ import annotations

import argparse
import sys
from pathlib import Path

from post_validator import post_validate
from tools.command_surface import format_command_report


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="audit_workbook",
        description="Audit a generated XLSX workbook using the post-validation layer.",
    )
    parser.add_argument("xlsx_path", type=Path, help="generated .xlsx workbook path")
    parser.add_argument("--template", type=Path, required=True, help="template.xlsx path")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    if not args.xlsx_path.exists():
        print(f"ERROR: workbook not found: {args.xlsx_path}", file=sys.stderr)
        return 2
    if args.xlsx_path.suffix.lower() != ".xlsx":
        print(f"ERROR: workbook must be an .xlsx file: {args.xlsx_path}", file=sys.stderr)
        return 2
    if not args.template.exists():
        print(f"ERROR: template not found: {args.template}", file=sys.stderr)
        return 2

    report = post_validate(args.xlsx_path, args.template)
    summary = [
        "/v8-xlsx:audit <xlsx> — Audit a generated workbook.",
        f"Errors: {report.error_count}",
        f"Findings: {len(report.all_issues)}",
        "Reuses the existing post-validation logic from post_validator/orchestrator.py.",
    ]
    next_action = (
        "Review reported findings before shipping the workbook."
        if not report.passed
        else "Proceed to snapshot or manual review."
    )
    print(
        format_command_report(
            status="success" if report.passed else "failed",
            artifacts=[str(args.xlsx_path)],
            summary=summary,
            next_action=next_action,
        )
    )
    return 0 if report.passed else 1


if __name__ == "__main__":
    sys.exit(main())
