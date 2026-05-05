# claude-kit-export — Project Context (Scan Report)

> Vibecode Kit v5.0 — BƯỚC 1 (SCAN)
> Coding workspace: D:\scripts\claude-kit-export
> Scanned: 2026-05-04

---

## SCAN REPORT

### TECH_STACK
- Primary language in workspace: Python
- Core package: `v8_md_to_xlsx` (package metadata still named `v6-md-to-xlsx` in `v8_md_to_xlsx/pyproject.toml:1`)
- Runtime dependencies: `openpyxl`, `pydantic`, `pyyaml`, `pillow`, `rapidfuzz`
- Dev tooling: `pytest`, `pytest-cov`, `hypothesis`, `ruff`, `mypy`
- Optional browser automation/capture path: Playwright-based screenshot capture via `v8_md_to_xlsx/cli.py:68` and `v8_md_to_xlsx/_inspect_dom.py:4`

### EXISTING_MODULES
- `v8_md_to_xlsx/cli.py` — main CLI entry for MD → XLSX pipeline
- `v8_md_to_xlsx/models/` — strict sheet/document models
- `v8_md_to_xlsx/parser/` — markdown section/table/layout parsers
- `v8_md_to_xlsx/validator/` — schema and cross-sheet validation
- `v8_md_to_xlsx/injector/` — template loading, named range resolution, sheet writers
- `v8_md_to_xlsx/post_validator/` — output workbook validation
- `v8_md_to_xlsx/renderer/` — XLSX → HTML snapshots
- `v8_md_to_xlsx/rri/` — review-repair orchestration
- `v8_md_to_xlsx/capturer/` — screenshot capture/annotation flow
- `v8_md_to_xlsx/tools/` — utility scripts, sample runs, audits, template builders
- `v8_md_to_xlsx/tests/` — unit/integration/e2e-style pytest suites
- Root-level helper scripts (`json_to_markdown.py`, `extract_datagrid_advanced.py`, etc.) — ad hoc utilities outside the core package

### PATTERNS_DETECTED
- Layered pipeline architecture: parser → validator → injector → post-validator → renderer/RRI
- CLI orchestration pattern with `argparse` and typed config objects
- Strict validation/testing orientation with pytest markers and mypy strict mode
- Template-driven Excel generation using named ranges and openpyxl writers
- Screenshot-assisted layout capture path integrated into the document generation flow
- Strong reliance on focused modules per concern instead of one monolith

### REUSABLE_COMPONENTS
- `injector/merge_safe_writer.py` — reusable merged-cell-safe row insertion logic
- `injector/named_range_resolver.py` — reusable named-range anchor resolution
- `validator/validation_report.py` — reusable validation aggregation/reporting
- `renderer/html_snapshot.py` — reusable HTML preview generation
- `capturer/` modules — reusable screenshot capture and annotation helpers
- `tests/helpers/` — fixture loader, cell snapshot, xlsx differ helpers

### GAPS_DETECTED
- `v8_md_to_xlsx/README.md:25` documents parser coverage gaps for several sheet/table types
- `v8_md_to_xlsx/README.md:29` documents deferred screenshot image re-injection limitation
- `v8_md_to_xlsx/README.md:31` documents incomplete style fidelity diff work
- Product/workspace-level docs were missing prior to this scan (`coding-packs/` did not exist)
- Root workspace has multiple standalone scripts without a single unifying package/story

### CODE_HEALTH
- Good signals: typed Python package metadata, strict mypy, ruff, pytest markers, substantial test suite, modular architecture
- Caution signals: duplicated directory structures like `models/models`, `parser/parser`, `injector/injector`, `validator/validator`, `renderer/renderer`, `rri/rri`, `post_validator/post_validator`, `tools/tools`, and mirrored `tests/tests`
- Naming drift between package/version docs (`v6_md_to_xlsx` vs `v8_md_to_xlsx`) suggests migration residue
- Workspace is not a git repository at the root, reducing branch/history visibility for the whole workspace

### ESTIMATED_SIZE
- Workspace scope: medium
- Core project scope (`v8_md_to_xlsx`): medium-to-large Python application with ~10 major subsystems
- Test surface: large enough to support safe refactors, with unit/integration/e2e markers present

---

## Auto-Answered Requirements (for RRI)
- The main product in this workspace is a Python-based Markdown-to-XLSX generator centered on `v8_md_to_xlsx`.
- The pipeline already supports validation, workbook injection, HTML snapshots, and optional screenshot capture.
- The project expects Python 3.10+ and pytest-based testing.
- The codebase favors modular subsystems over one-file implementations.

## Constraints
- Respect existing Python toolchain from `v8_md_to_xlsx/pyproject.toml:1` and `v8_md_to_xlsx/pytest.ini:1`.
- Prefer patterns already used in the core package rather than inventing a second architecture beside it.
- Preserve named-range/template-driven workbook assumptions in injector flows.
- Keep compatibility with Windows paths because CLI defaults include Windows-specific paths in `v8_md_to_xlsx/cli.py:47`.

## Risks / Tech Debt
- Duplicate nested package trees may cause import ambiguity and maintenance drift.
- Version/name drift (`v6` naming inside `v8` directory) can confuse tooling and contributors.
- Root-level scripts may bypass shared abstractions and testing conventions.
- Some documented limitations in parser/style/image fidelity remain unresolved and should be treated as active scope constraints.
