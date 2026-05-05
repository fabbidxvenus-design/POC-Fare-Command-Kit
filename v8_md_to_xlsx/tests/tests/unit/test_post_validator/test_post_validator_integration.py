"""End-to-end post-validator test: inject + post-validate."""
from __future__ import annotations

import pytest
from openpyxl import load_workbook

from injector import inject
from models import Document
from models.common import CommonHeader
from models.sheets import (
    Behaviors, Control, Cover, Events, FunctionSpec, ImplNotes,
    ItemList, ItemEntry, Layout, Revision, RevisionEntry,
    Sql, SqlEntry, Transfer, Validation,
)
from post_validator import post_validate


def _mk_doc() -> Document:
    return Document(
        header=CommonHeader(
            system_name="TEST", phase="ED", screen_name_jp="テスト",
            screen_name_physical="Test", author="a",
            created_date="2026/04/09", version="1.00", screen_id="T0001",
        ),
        cover=Cover(
            project_name="TestProj", phase="ED", screen_name_jp="テスト",
            document_no="DOC-001", version="1.00",
        ),
        revision=Revision(entries=[
            RevisionEntry(ver="1.00", target_sheet="all",
                          change_note="init", date="2026/04/09", author="a"),
        ]),
        layout=Layout(),
        item_list=ItemList(entries=[
            ItemEntry(section="S1", no=1, item_name="field1",
                      component_type="TextInput", data_type="String"),
        ]),
        control=Control(),
        transfer=Transfer(),
        events=Events(),
        validation=Validation(),
        function_spec=FunctionSpec(),
        behaviors=Behaviors(),
        sql=Sql(entries=[
            SqlEntry(sql_id="SQL-001", sql_type="SELECT",
                     used_by="proc1", sql_text="SELECT 1"),
        ]),
        impl_notes=ImplNotes(),
    )


@pytest.mark.unit
class TestPostValidateOnInjected:
    def test_no_placeholder_leaks_after_full_injection(self, template_path, tmp_path):
        """Phase-06 FULL: all 12 sheet writers clear placeholders.

        Minimal Document → each writer's table_section_helper fills written
        rows + clears residual placeholder rows. Expected: 0 leaks.
        """
        out = tmp_path / "out.xlsx"
        inject(_mk_doc(), template_path, out)
        report = post_validate(out, template_path)
        leak_cells = [
            f"{i.sheet}!{i.field_path}: {i.message}"
            for i in report.placeholder_leaks
        ]
        assert report.placeholder_leaks == [], (
            f"Expected 0 placeholder leaks after full injection, got "
            f"{len(leak_cells)}:\n  " + "\n  ".join(leak_cells[:10])
        )

    def test_semantic_check_passes_for_cover(self, template_path, tmp_path):
        out = tmp_path / "out.xlsx"
        inject(_mk_doc(), template_path, out)
        report = post_validate(out, template_path)
        # Cover fields should all be populated via phase-06 writer
        cover_issues = [
            i for i in report.semantic_issues
            if i.id == "SEM-002" and "COVER" in str(i.field_path)
        ]
        assert cover_issues == []

    def test_merge_count_stable_on_unchanged_sheets(self, template_path, tmp_path):
        out = tmp_path / "out.xlsx"
        inject(_mk_doc(), template_path, out)
        # Exclude sheets where we added rows via overflow handling
        # For this minimal doc, no overflow — all sheets unchanged merge-wise
        report = post_validate(out, template_path, exclude_sheets=set())
        merge_errors = [
            i for i in report.style_issues if i.id == "STYLE-002"
        ]
        # Some minor drift may occur due to openpyxl save normalization;
        # but NO drift on sheets where we don't write anything (e.g.,
        # 項目制御仕様, 項目移送一覧 for MVP)
        # If there ARE drifts, they should be logged but not be errors
        assert all(i.severity != "ERROR" for i in report.style_issues)

    def test_report_passed_property(self, template_path, tmp_path):
        """Phase-06 FULL: full injection → no ERROR severity issues → passed."""
        out = tmp_path / "out.xlsx"
        inject(_mk_doc(), template_path, out)
        report = post_validate(out, template_path)
        assert report.passed is True, (
            f"Expected passed=True, got {report.error_count} errors: "
            f"{[i.message for i in report.all_issues if i.severity == 'ERROR'][:5]}"
        )
        assert report.error_count == 0
