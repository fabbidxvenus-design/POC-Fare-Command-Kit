"""Render an xlsx workbook as HTML — one file per sheet + index.

Merged cells → rowspan/colspan. Each sheet is a standalone `<table>` with
inline CSS for JP font fallback and border rendering. Output is 1 HTML file
per sheet plus an `index.html` that links them all.
"""
from __future__ import annotations

import html
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.utils.cell import range_boundaries
from openpyxl.worksheet.worksheet import Worksheet

CSS = """
<style>
body { font-family: "MS PGothic", "ヒラギノ角ゴシック", sans-serif; margin: 20px; }
table.xlsx { border-collapse: collapse; }
table.xlsx td { border: 1px solid #666; padding: 3px 5px; vertical-align: top;
                min-width: 20px; font-size: 11px; white-space: pre-wrap; }
table.xlsx td.merged-head { background: #BDD7EE; font-weight: bold; }
h1 { color: #333; }
.meta { color: #888; font-size: 11px; }
.sheet-link { display: inline-block; margin: 5px 10px 5px 0; padding: 5px 10px;
              background: #eef; border-radius: 3px; text-decoration: none; }
</style>
"""


def _get_merged_ranges_map(ws: Worksheet) -> dict[tuple[int, int], tuple[int, int]]:
    """Build a map {(row, col): (rowspan, colspan)} for the top-left of each merge."""
    mapping: dict[tuple[int, int], tuple[int, int]] = {}
    covered: set[tuple[int, int]] = set()
    for rng in ws.merged_cells.ranges:
        min_col, min_row, max_col, max_row = range_boundaries(str(rng))
        mapping[(min_row, min_col)] = (max_row - min_row + 1, max_col - min_col + 1)
        for r in range(min_row, max_row + 1):
            for c in range(min_col, max_col + 1):
                if (r, c) != (min_row, min_col):
                    covered.add((r, c))
    return mapping, covered  # type: ignore[return-value]


def _render_sheet(ws: Worksheet) -> str:
    """Return HTML `<table>` string for a single worksheet."""
    merges, covered = _get_merged_ranges_map(ws)  # type: ignore[misc]
    rows_html: list[str] = []
    max_row = ws.max_row
    max_col = ws.max_column

    for r in range(1, max_row + 1):
        cells: list[str] = []
        for c in range(1, max_col + 1):
            if (r, c) in covered:
                continue
            cell = ws.cell(row=r, column=c)
            value = cell.value if cell.value is not None else ""
            val_str = html.escape(str(value))
            attrs: list[str] = []
            if (r, c) in merges:
                rowspan, colspan = merges[(r, c)]
                if rowspan > 1:
                    attrs.append(f'rowspan="{rowspan}"')
                if colspan > 1:
                    attrs.append(f'colspan="{colspan}"')
            if r <= 5:  # header-ish rows
                attrs.append('class="merged-head"')
            attr_str = " " + " ".join(attrs) if attrs else ""
            cells.append(f"<td{attr_str}>{val_str}</td>")
        rows_html.append("<tr>" + "".join(cells) + "</tr>")

    return (
        f'<h1>{html.escape(ws.title)}</h1>'
        '<table class="xlsx">'
        + "".join(rows_html)
        + "</table>"
    )


def _render_index(sheet_names: list[str], out_dir: Path) -> str:
    """Render index.html linking all sheet files."""
    links = "\n".join(
        f'<a class="sheet-link" href="{html.escape(n)}.html">{html.escape(n)}</a>'
        for n in sheet_names
    )
    return (
        f"<!doctype html><html lang='ja'><head><meta charset='utf-8'>"
        f"<title>XLSX Snapshot</title>{CSS}</head><body>"
        f"<h1>XLSX Snapshot Index</h1>"
        f"<p class='meta'>{len(sheet_names)} sheets</p>"
        f"{links}</body></html>"
    )


def render_html(xlsx_path: Path, out_dir: Path) -> list[Path]:
    """Render a workbook as HTML files under out_dir.

    Returns the list of all generated file paths (index.html + N sheet HTMLs).
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    wb = load_workbook(xlsx_path, keep_vba=False)
    paths: list[Path] = []

    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        body = _render_sheet(ws)
        doc = (
            f"<!doctype html><html lang='ja'><head><meta charset='utf-8'>"
            f"<title>{html.escape(sheet_name)}</title>{CSS}</head>"
            f"<body><p class='meta'><a href='index.html'>&larr; index</a></p>"
            f"{body}</body></html>"
        )
        p = out_dir / f"{sheet_name}.html"
        p.write_text(doc, encoding="utf-8")
        paths.append(p)

    index = _render_index(wb.sheetnames, out_dir)
    index_path = out_dir / "index.html"
    index_path.write_text(index, encoding="utf-8")
    paths.append(index_path)
    return paths
