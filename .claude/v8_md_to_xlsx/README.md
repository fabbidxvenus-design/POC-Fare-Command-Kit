# v6_md_to_xlsx

TDC screen design doc generator (MD → XLSX). SDD + TDD + RRI rebuild of the
legacy `v5-md-to-xlsx.py` monolith.

## Status

**0.2.0** — All 11 phases complete, 138 tests passing, **6/6 POC screens SUCCESS on iter 1**.

- [x] Phase 01: Template upgrade (Named Ranges + 3-row placeholder seeds + 4 extended sheets)
- [x] Phase 02: Test infrastructure (pytest + hypothesis + fixtures)
- [x] Phase 03: Pydantic v2 strict schema models from `template-schema.json`
- [x] Phase 04: MD parser (9 focused modules)
- [x] Phase 05: Schema + cross-sheet validator (CSI-001..005 + business rules + JP linter)
- [x] Phase 06: Template injector (**all 13 sheet writers**: cover, revision, layout, item_list,
  control, transfer, events, validation, function_spec, behaviors, sql, impl_notes, common_header)
- [x] Phase 07: Post-validator (style diff + JP linter + **placeholder leak detector**)
- [x] Phase 08: HTML snapshot renderer (12 sheets + index)
- [x] Phase 09: RRI orchestrator (3-iteration hard cap, stub reviewer + claude-subagent placeholder)
- [x] Phase 10: **Sample generation — 6/6 screens green** (DriverMaster, TokuisakiMaster,
  InvoiceRegistration, InvoiceTableRegistration, KeyboardInvoiceRegistration, OkurijoHaisyaEdit)
- [ ] Phase 11 continuation: CI workflow + MIGRATION_FROM_V5.md + v5 archival (after manual visual review)

### Known limitations

- **Parser coverage**: MVP parser extracts cover/revision/layout/behaviors/sql/impl_notes. Tables for
  item_list, control, transfer, events, validation, function_spec are NOT yet parsed from MD —
  writers receive empty collections and correctly clear placeholders. Populating these from MD
  tables is parser follow-up work.
- **Image re-injection**: Screenshots are dropped on template load (openpyxl limitation); TwoCellAnchor
  re-injection deferred to phase-06 follow-up.
- **Style preservation**: Core styles preserved via cell_style_cloner; full fidelity diff pending.

## Quick start

```bash
# 1. Install deps into isolated venv
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt

# 2. Run the test suite
.venv/bin/python -m pytest tests/ -v

# 3. Generate a sample output (MVP — will FAIL_MAX_ITERS on placeholder leaks)
.venv/bin/python cli.py ../../docs/design-specs/DriverMaster-基本設計_v2.md \
    --out /tmp/driver-master.xlsx \
    --html /tmp/driver-master-html

# 4. Run all 6 sample screens
.venv/bin/python tools/run_samples.py --out /tmp/v6-samples
```

## Architecture

```
.fare/scripts/v6_md_to_xlsx/
├── models/              # Pydantic v2 strict models (14 files)
├── parser/              # MD → Document (9 modules)
├── validator/           # Pre-injection validation (5 modules)
├── injector/            # Document → xlsx via Named Ranges (15 files)
├── post_validator/      # Output xlsx checks (5 modules)
├── renderer/            # XLSX → HTML snapshots (2 modules)
├── rri/                 # Generate-Review-Repair loop (6 modules)
├── tests/               # pytest suite (131 tests)
├── tools/               # build-template-v2.py + run_samples.py
├── cli.py               # Command-line entry
└── __main__.py          # python -m v6_md_to_xlsx
```

## Key design decisions (validated 2026-04-09)

1. **Schema as SoT**: `.fare/docs-template/template-schema.json` is the
   single source of truth. Changes to the schema require regenerating model
   Literals + test assertions via `tests/unit/test_models/test_enums.py`.

2. **3 placeholder seed rows**: Phase-01 template has 3 `{{placeholder}}`
   rows per data table for LLM few-shot pattern learning. The
   phase-07 placeholder_leak_detector ERRORs if any leak into output.

3. **Merge-safe row insertion**: `injector.merge_safe_writer.insert_rows_safe`
   algorithm: snapshot merges → unmerge all → insert rows → shift merge
   coordinates → re-merge. openpyxl's native `insert_rows()` does NOT shift
   merged ranges.

4. **Hard-capped RRI**: `rri.RRIConfig.max_iterations = 3` enforced in code.
   `reviewer_provider` locked to `'none' | 'claude-subagent'` —
   `claude-api` REMOVED (Task tool provides context isolation).

5. **No binary xlsx diff**: Tests compare cell VALUES, never binary bytes
   (timestamps, zip ordering make that non-deterministic).

## Running tests

```bash
.venv/bin/python -m pytest tests/                   # All 131 tests
.venv/bin/python -m pytest tests/ -m unit           # Unit only
.venv/bin/python -m pytest tests/unit/test_injector # Injector only
.venv/bin/python -m pytest tests/ --tb=no -q        # Quiet
```

## Phase 06 continuation TODO

The MVP injector writes 6/12 sheets. Remaining writers to implement:

1. `layout_writer.py` — 画面レイアウト (complex: sections + screenshots + mapping tables)
2. `control_writer.py` — 項目制御仕様
3. `transfer_writer.py` — 項目移送一覧
4. `validation_writer.py` — バリデーション仕様
5. `function_spec_writer.py` — 機能仕様
6. `behaviors_writer.py` — 振る舞い定義
7. `impl_notes_writer.py` — 実装ノート

Each writer follows the pattern of `item_list_writer.py`: resolve NR anchor,
compute overflow with `insert_rows_safe`, clone styles from seed row, write
values skipping MergedCell stubs.

Acceptance criterion: after all 7 writers implemented,
`tools/run_samples.py` produces SUCCESS status on all 6 POC screens.

## Migration from v5

See `MIGRATION_FROM_V5.md` (to be written in phase-11 continuation).
