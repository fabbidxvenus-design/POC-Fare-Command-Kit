from __future__ import annotations

import argparse
from pathlib import Path

from injector import inject
from models import Document
from models.common import CommonHeader
from models.sheets import (
    Behaviors,
    Control,
    Cover,
    Events,
    FunctionSpec,
    ImplNotes,
    ItemEntry,
    ItemList,
    Layout,
    Revision,
    RevisionEntry,
    Sql,
    SqlEntry,
    Transfer,
    Validation,
)
from tools.audit_workbook import main as audit_main
from tools.snapshot_workbook import main as snapshot_main


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="e2e_smoke",
        description="Run a local end-to-end smoke test for the v8 XLSX wrapper flow.",
    )
    parser.add_argument("--out-dir", type=Path, required=True, help="directory for generated smoke artifacts")
    return parser.parse_args(argv)


def _mk_doc() -> Document:
    return Document(
        header=CommonHeader(
            system_name="TEST",
            phase="ED",
            screen_name_jp="テスト",
            screen_name_physical="Test",
            author="a",
            created_date="2026/04/09",
            version="1.00",
            screen_id="T0001",
        ),
        cover=Cover(
            project_name="TestProj",
            phase="ED",
            screen_name_jp="テスト",
            document_no="DOC-001",
            version="1.00",
        ),
        revision=Revision(entries=[
            RevisionEntry(
                ver="1.00",
                target_sheet="all",
                change_note="init",
                date="2026/04/09",
                author="a",
            ),
        ]),
        layout=Layout(),
        item_list=ItemList(entries=[
            ItemEntry(
                section="S1",
                no=1,
                item_name="field1",
                component_type="TextInput",
                data_type="String",
            ),
        ]),
        control=Control(),
        transfer=Transfer(),
        events=Events(),
        validation=Validation(),
        function_spec=FunctionSpec(),
        behaviors=Behaviors(),
        sql=Sql(entries=[
            SqlEntry(
                sql_id="SQL-001",
                sql_type="SELECT",
                used_by="proc1",
                sql_text="SELECT 1",
            ),
        ]),
        impl_notes=ImplNotes(),
    )


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    out_dir = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    workbook_path = out_dir / "e2e-workbook.xlsx"
    html_dir = out_dir / "html"
    template_path = Path(__file__).resolve().parents[1] / "docs-template" / "template.xlsx"

    inject(_mk_doc(), template_path, workbook_path)

    audit_exit_code = audit_main([
        str(workbook_path),
        "--template",
        str(template_path),
    ])
    if audit_exit_code not in (0, 1):
        return audit_exit_code

    snapshot_exit_code = snapshot_main([
        str(workbook_path),
        "--out-dir",
        str(html_dir),
    ])
    if snapshot_exit_code != 0:
        return snapshot_exit_code

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
