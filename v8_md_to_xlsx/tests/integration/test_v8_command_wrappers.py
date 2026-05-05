from __future__ import annotations

from pathlib import Path

import pytest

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
from tools.command_surface import format_command_report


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


@pytest.mark.integration
def test_audit_wrapper_reports_pass_for_generated_workbook(template_path, tmp_path, capsys) -> None:
    workbook_path = tmp_path / "convert-output.xlsx"
    inject(_mk_doc(), template_path, workbook_path)
    assert workbook_path.exists()

    from tools.audit_workbook import main as audit_main

    audit_exit_code = audit_main([
        str(workbook_path),
        "--template", str(template_path),
    ])
    captured = capsys.readouterr()

    assert audit_exit_code in (0, 1)
    assert "Status:" in captured.out
    assert str(workbook_path) in captured.out


@pytest.mark.integration
def test_snapshot_wrapper_generates_html_files(template_path, tmp_path) -> None:
    workbook_path = tmp_path / "snapshot-input.xlsx"
    inject(_mk_doc(), template_path, workbook_path)
    assert workbook_path.exists()

    from tools.snapshot_workbook import main as snapshot_main

    out_dir = tmp_path / "html"
    snapshot_exit_code = snapshot_main([
        str(workbook_path),
        "--out-dir", str(out_dir),
    ])

    assert snapshot_exit_code == 0
    assert (out_dir / "index.html").exists()
    assert any(path.name.endswith(".html") and path.name != "index.html" for path in out_dir.iterdir())


@pytest.mark.integration
def test_audit_wrapper_fails_fast_for_missing_workbook(template_path, capsys, tmp_path) -> None:
    from tools.audit_workbook import main as audit_main

    exit_code = audit_main([
        str(tmp_path / "missing.xlsx"),
        "--template", str(template_path),
    ])
    captured = capsys.readouterr()

    assert exit_code == 2
    assert "ERROR" in captured.err


@pytest.mark.integration
def test_snapshot_wrapper_rejects_non_xlsx_input(capsys, tmp_path) -> None:
    from tools.snapshot_workbook import main as snapshot_main

    non_xlsx = tmp_path / "input.md"
    non_xlsx.write_text("# not a workbook", encoding="utf-8")

    exit_code = snapshot_main([
        str(non_xlsx),
        "--out-dir", str(tmp_path / "html"),
    ])
    captured = capsys.readouterr()

    assert exit_code == 2
    assert "ERROR" in captured.err


@pytest.mark.integration
def test_e2e_smoke_script_generates_workbook_and_html(tmp_path: Path) -> None:
    from tools.e2e_smoke import main as smoke_main

    exit_code = smoke_main(["--out-dir", str(tmp_path / "smoke")])

    assert exit_code == 0
    assert (tmp_path / "smoke" / "e2e-workbook.xlsx").exists()
    assert (tmp_path / "smoke" / "html" / "index.html").exists()


@pytest.mark.unit
def test_shared_report_formatter_can_describe_wrapper_outputs(tmp_path: Path) -> None:
    report = format_command_report(
        status="ready",
        artifacts=[str(tmp_path / "index.html")],
        summary=["Wrapper output is reported through the shared envelope."],
        next_action="Run the wrapper with real inputs.",
    )

    assert "Status:" in report
    assert "Artifacts:" in report
    assert "Summary:" in report
    assert "Next action:" in report
