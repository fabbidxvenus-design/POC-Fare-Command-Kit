"""Bug condition exploration tests for layout-placeholder-leak-fix.

This test file contains bug condition exploration tests that verify
`{{layout_rule}}`, `{{layout_composition}}`, `{{layout_transition}}`
placeholders are cleared after `_write_s0` when any S0 block has 2+ elements.

CRITICAL: The TestBugConditionExploration tests encode the EXPECTED behavior
(after fix). When run on UNFIXED code, they MUST FAIL to confirm the bug exists.
Test failures on unfixed code are the SUCCESS case for exploration tests.

**Validates: Requirements 1.1, 1.2**
"""
from __future__ import annotations

import pytest
from openpyxl import Workbook

from models.sheets.layout import Layout
from injector.sheet_writers.layout_writer import _write_s0

# Column AG = 33 — the column used for S0 repeating block placeholders
_AG = 33


def _make_ws_with_placeholders() -> object:
    """Build a fresh in-memory worksheet with placeholder strings at template rows.

    Template rows (matching layout_writer._S0_TEMPLATE_ROWS):
      row 9  = {{layout_function}}
      row 16 = {{layout_rule}}
      row 22 = {{layout_composition}}
      row 26 = {{layout_transition}}

    All placeholders are written to column AG (33), which is the column
    used by _write_s0 for the repeating S0 blocks.
    """
    wb = Workbook()
    ws = wb.active

    ws.cell(row=9,  column=_AG).value = "{{layout_function}}"
    ws.cell(row=16, column=_AG).value = "{{layout_rule}}"
    ws.cell(row=22, column=_AG).value = "{{layout_composition}}"
    ws.cell(row=26, column=_AG).value = "{{layout_transition}}"

    return ws


def _all_cell_values(ws) -> list[object]:
    """Return all non-None cell values in the worksheet."""
    values = []
    for row in ws.iter_rows():
        for cell in row:
            if cell.value is not None:
                values.append(cell.value)
    return values


@pytest.mark.unit
class TestBugConditionExploration:
    """Bug condition exploration tests — EXPECTED TO FAIL on unfixed code.

    **Validates: Requirements 1.1, 1.2**

    These tests assert the EXPECTED behavior: after calling `_write_s0` with
    a layout that has 2+ functions, no `{{layout_rule}}`, `{{layout_composition}}`,
    or `{{layout_transition}}` placeholder should remain anywhere in the worksheet.

    On UNFIXED code this test FAILS because:
    - `_write_s0` inserts 1 extra row after row 9 (for the 2nd function)
    - This shifts `{{layout_rule}}` from row 16 → row 17
    - But the code still writes to row 16 (hardcoded), leaving row 17 untouched
    - So `{{layout_rule}}` remains at row 17 → assertion fails

    That failure IS the success case: it proves the bug exists.
    """

    def test_no_layout_rule_placeholder_after_write_s0_with_two_functions(self):
        """Property 1: Bug Condition — {{layout_rule}} must not remain after _write_s0.

        **Validates: Requirements 1.1, 1.2**

        Scoped to the concrete failing case: layout.functions = ["F1", "F2"].
        Inserting 1 extra row after row 9 shifts the rule template to row 17,
        but unfixed code writes to row 16 — leaving {{layout_rule}} at row 17.

        EXPECTED ON UNFIXED CODE: FAILS (confirms bug — {{layout_rule}} still at row 17)
        EXPECTED AFTER FIX: PASSES ({{layout_rule}} cleared at correct shifted row)
        """
        ws = _make_ws_with_placeholders()

        layout = Layout(functions=["F1", "F2"])
        _write_s0(ws, layout, "テスト画面")

        all_values = _all_cell_values(ws)

        assert "{{layout_rule}}" not in all_values, (
            f"Bug confirmed: {{{{layout_rule}}}} placeholder still present in worksheet "
            f"after _write_s0 with layout.functions=['F1', 'F2']. "
            f"Expected: placeholder cleared at shifted row 17. "
            f"Actual cell values found: {[v for v in all_values if isinstance(v, str) and '{{' in v]}"
        )

    def test_no_layout_composition_placeholder_after_write_s0_with_two_functions(self):
        """Property 1: Bug Condition — {{layout_composition}} must not remain after _write_s0.

        **Validates: Requirements 1.1, 1.2**

        With layout.functions = ["F1", "F2"], 1 extra row is inserted after row 9,
        shifting composition template from row 22 → row 23.
        Unfixed code writes to row 22, leaving {{layout_composition}} at row 23.

        EXPECTED ON UNFIXED CODE: FAILS (confirms bug)
        EXPECTED AFTER FIX: PASSES
        """
        ws = _make_ws_with_placeholders()

        layout = Layout(functions=["F1", "F2"])
        _write_s0(ws, layout, "テスト画面")

        all_values = _all_cell_values(ws)

        assert "{{layout_composition}}" not in all_values, (
            f"Bug confirmed: {{{{layout_composition}}}} placeholder still present in worksheet "
            f"after _write_s0 with layout.functions=['F1', 'F2']. "
            f"Expected: placeholder cleared at shifted row 23. "
            f"Actual cell values found: {[v for v in all_values if isinstance(v, str) and '{{' in v]}"
        )

    def test_no_layout_transition_placeholder_after_write_s0_with_two_functions(self):
        """Property 1: Bug Condition — {{layout_transition}} must not remain after _write_s0.

        **Validates: Requirements 1.1, 1.2**

        With layout.functions = ["F1", "F2"], 1 extra row is inserted after row 9,
        shifting transition template from row 26 → row 27.
        Unfixed code writes to row 26, leaving {{layout_transition}} at row 27.

        EXPECTED ON UNFIXED CODE: FAILS (confirms bug)
        EXPECTED AFTER FIX: PASSES
        """
        ws = _make_ws_with_placeholders()

        layout = Layout(functions=["F1", "F2"])
        _write_s0(ws, layout, "テスト画面")

        all_values = _all_cell_values(ws)

        assert "{{layout_transition}}" not in all_values, (
            f"Bug confirmed: {{{{layout_transition}}}} placeholder still present in worksheet "
            f"after _write_s0 with layout.functions=['F1', 'F2']. "
            f"Expected: placeholder cleared at shifted row 27. "
            f"Actual cell values found: {[v for v in all_values if isinstance(v, str) and '{{' in v]}"
        )

    def test_no_layout_placeholders_remain_after_write_s0_with_two_functions(self):
        """Property 1: Bug Condition — combined assertion, no layout placeholders remain.

        **Validates: Requirements 1.1, 1.2**

        Single combined test: after _write_s0 with 2 functions, none of the
        three downstream placeholders (rule, composition, transition) should remain.

        EXPECTED ON UNFIXED CODE: FAILS — shows which placeholders leaked
        EXPECTED AFTER FIX: PASSES
        """
        ws = _make_ws_with_placeholders()

        layout = Layout(functions=["F1", "F2"])
        _write_s0(ws, layout, "テスト画面")

        leaked = [
            v for v in _all_cell_values(ws)
            if isinstance(v, str) and v in {
                "{{layout_rule}}",
                "{{layout_composition}}",
                "{{layout_transition}}",
            }
        ]

        # Also report which rows still hold placeholders (for counterexample docs)
        leaked_rows = []
        for row in ws.iter_rows():
            for cell in row:
                if isinstance(cell.value, str) and "{{layout_" in cell.value:
                    leaked_rows.append((cell.row, cell.column, cell.value))

        assert leaked == [], (
            f"Bug confirmed: {len(leaked)} placeholder(s) still present after "
            f"_write_s0 with layout.functions=['F1', 'F2'].\n"
            f"Leaked placeholders: {leaked}\n"
            f"Cell locations (row, col, value): {leaked_rows}\n"
            f"Root cause: _write_s0 inserts 1 extra row after row 9 but does not "
            f"update template rows for rule (16→17), composition (22→23), transition (26→27)."
        )


# ---------------------------------------------------------------------------
# Preservation property tests — EXPECTED TO PASS on unfixed code
# ---------------------------------------------------------------------------

from hypothesis import given, settings
from hypothesis import strategies as st


def _cell_values_dict(ws) -> dict[tuple[int, int], object]:
    """Return {(row, col): value} for all non-None cells in the worksheet."""
    result = {}
    for row in ws.iter_rows():
        for cell in row:
            if cell.value is not None:
                result[(cell.row, cell.column)] = cell.value
    return result


@pytest.mark.unit
class TestPreservationProperties:
    """Preservation property tests — EXPECTED TO PASS on unfixed code.

    **Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5**

    Property 2: For any Layout where isBugCondition = False (each block has
    0 or 1 elements), the current _write_s0 SHALL produce no remaining
    {{layout_*}} placeholder strings in the worksheet.

    These tests observe and encode the CORRECT baseline behavior on non-buggy
    inputs so that the fix can be verified to preserve this behavior.
    """

    # Use printable ASCII to avoid openpyxl IllegalCharacterError on control chars
    _printable_text = st.text(
        alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd", "Zs"), min_codepoint=0x20),
        min_size=1,
        max_size=10,
    )

    @given(
        functions=st.lists(_printable_text, min_size=0, max_size=1),
        business_rules=st.lists(_printable_text, min_size=0, max_size=1),
        screen_composition=st.lists(_printable_text, min_size=0, max_size=1),
        screen_transitions=st.lists(_printable_text, min_size=0, max_size=1),
    )
    @settings(max_examples=50)
    def test_no_layout_placeholders_remain_for_non_buggy_layouts(
        self,
        functions: list[str],
        business_rules: list[str],
        screen_composition: list[str],
        screen_transitions: list[str],
    ) -> None:
        """Property 2: No {{layout_*}} placeholders remain after _write_s0 for non-buggy inputs.

        **Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5**

        For any Layout where each block has 0 or 1 elements (isBugCondition = False),
        _write_s0 must clear all {{layout_*}} placeholders without crash.

        EXPECTED ON UNFIXED CODE: PASSES (baseline behavior to preserve)
        EXPECTED AFTER FIX: PASSES (no regression)
        """
        # isBugCondition = False: each block has at most 1 element
        assert len(functions) <= 1
        assert len(business_rules) <= 1
        assert len(screen_composition) <= 1
        assert len(screen_transitions) <= 1

        ws = _make_ws_with_placeholders()
        layout = Layout(
            functions=functions,
            business_rules=business_rules,
            screen_composition=screen_composition,
            screen_transitions=screen_transitions,
        )

        # Should not raise
        _write_s0(ws, layout, "テスト画面")

        # No {{layout_*}} placeholder should remain anywhere in the worksheet
        leaked = [
            (cell.row, cell.column, cell.value)
            for row in ws.iter_rows()
            for cell in row
            if isinstance(cell.value, str) and "{{layout_" in cell.value
        ]

        assert leaked == [], (
            f"Preservation violated: {{{{layout_*}}}} placeholder(s) still present "
            f"after _write_s0 with non-buggy layout "
            f"(functions={functions}, rules={business_rules}, "
            f"composition={screen_composition}, transitions={screen_transitions}).\n"
            f"Leaked cells (row, col, value): {leaked}"
        )

    def test_single_element_each_block_writes_to_original_rows(self) -> None:
        """Property 2: Single-element layout writes to original template rows.

        **Validates: Requirements 3.1**

        With exactly 1 element per block, _write_s0 must write to the original
        template rows (9, 16, 22, 26) and clear all placeholders.

        EXPECTED ON UNFIXED CODE: PASSES
        EXPECTED AFTER FIX: PASSES (no regression)
        """
        ws = _make_ws_with_placeholders()
        layout = Layout(
            functions=["F1"],
            business_rules=["R1"],
            screen_composition=["C1"],
            screen_transitions=["T1"],
        )

        _write_s0(ws, layout, "テスト画面")

        # Values should be written to original template rows
        assert ws.cell(row=9,  column=_AG).value == "・F1", (
            f"Expected '・F1' at row 9, got {ws.cell(row=9, column=_AG).value!r}"
        )
        assert ws.cell(row=16, column=_AG).value == "・R1", (
            f"Expected '・R1' at row 16, got {ws.cell(row=16, column=_AG).value!r}"
        )
        assert ws.cell(row=22, column=_AG).value == "・C1", (
            f"Expected '・C1' at row 22, got {ws.cell(row=22, column=_AG).value!r}"
        )
        assert ws.cell(row=26, column=_AG).value == "・T1", (
            f"Expected '・T1' at row 26, got {ws.cell(row=26, column=_AG).value!r}"
        )

        # No placeholders should remain
        leaked = [
            (cell.row, cell.column, cell.value)
            for row in ws.iter_rows()
            for cell in row
            if isinstance(cell.value, str) and "{{layout_" in cell.value
        ]
        assert leaked == [], f"Placeholders leaked: {leaked}"

    def test_all_blocks_empty_clears_placeholders_without_crash(self) -> None:
        """Property 2: Empty layout clears all placeholders without crash.

        **Validates: Requirements 3.2**

        With all blocks empty, _write_s0 must clear placeholders at template
        rows 9, 16, 22, 26 without raising any exception.

        EXPECTED ON UNFIXED CODE: PASSES
        EXPECTED AFTER FIX: PASSES (no regression)
        """
        ws = _make_ws_with_placeholders()
        layout = Layout(
            functions=[],
            business_rules=[],
            screen_composition=[],
            screen_transitions=[],
        )

        # Must not raise
        _write_s0(ws, layout, "テスト画面")

        # All placeholder cells should be cleared (None)
        assert ws.cell(row=9,  column=_AG).value is None, (
            f"Expected None at row 9, got {ws.cell(row=9, column=_AG).value!r}"
        )
        assert ws.cell(row=16, column=_AG).value is None, (
            f"Expected None at row 16, got {ws.cell(row=16, column=_AG).value!r}"
        )
        assert ws.cell(row=22, column=_AG).value is None, (
            f"Expected None at row 22, got {ws.cell(row=22, column=_AG).value!r}"
        )
        assert ws.cell(row=26, column=_AG).value is None, (
            f"Expected None at row 26, got {ws.cell(row=26, column=_AG).value!r}"
        )
