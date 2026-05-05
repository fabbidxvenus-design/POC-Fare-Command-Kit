# Implementation Plan: claude-global-command-kit

## Overview

Create the two slash command files, setup scripts, and property-based tests. All files are static content or pure-function logic — no changes to the existing `v8_md_to_xlsx` Python source are needed.

## Tasks

- [x] 1. Create slash command files
  - [x] 1.1 Create `v8_md_to_xlsx/.claude/commands/v8-generate.md`
    - Write the exact content from Appendix A of design.md
    - File must contain: path resolution snippet, V8_Root existence check, numbered file list, user prompts, CLI invocation pattern, and result reporting
    - _Requirements: 2.1, 2.3, 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7, 5.1, 5.2, 5.3_

  - [x] 1.2 Create `v8_md_to_xlsx/.claude/commands/v8-batch.md`
    - Write the exact content from Appendix B of design.md
    - File must contain: path resolution snippet, V8_Root existence check, file listing, output folder prompt, confirmation summary, sequential processing loop with `[i/N]` progress, and final summary
    - _Requirements: 2.1, 2.3, 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.7, 4.8, 4.9, 5.1, 5.2, 5.3_

- [x] 2. Create setup scripts
  - [x] 2.1 Create `v8_md_to_xlsx/setup.sh` (Mac/Linux)
    - Write the bash script from Appendix C of design.md
    - Script must: create `~/.claude/v8_md_to_xlsx/`, `design-specs/`, `out/`, `~/.claude/commands/`; rsync project files excluding `.venv/__pycache__/.git/design-specs/out`; copy both command files
    - _Requirements: 1.1, 1.2, 1.3, 1.4_

  - [x] 2.2 Create `v8_md_to_xlsx/setup.ps1` (Windows PowerShell)
    - Write the PowerShell script from Appendix C of design.md
    - Script must perform the same operations as setup.sh using Windows paths and `$env:USERPROFILE`
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 2.2_

- [x] 3. Checkpoint — verify file content
  - Confirm both `.md` command files exist at `v8_md_to_xlsx/.claude/commands/`
  - Confirm both setup scripts exist at `v8_md_to_xlsx/`
  - Ask the user if any content adjustments are needed before writing tests.

- [x] 4. Create property-based and unit tests
  - [x] 4.1 Create `v8_md_to_xlsx/tests/unit/test_command_kit/__init__.py`
    - Empty init file to make the directory a Python package
    - _Requirements: (test infrastructure)_

  - [x] 4.2 Write property test for Property 1 — no hardcoded absolute paths
    - File: `v8_md_to_xlsx/tests/unit/test_command_kit/test_properties.py`
    - `# Feature: claude-global-command-kit, Property 1: No hardcoded absolute paths in command files`
    - Read both `.md` files and assert no line matches `^(/Users|/home/|C:\\Users|/root)`
    - Use `@given(sampled_from([...]))` over the two command file paths
    - **Validates: Requirements 1.5, 2.1**

  - [x] 4.3 Write property test for Property 2 — OS-specific venv path selection
    - File: `v8_md_to_xlsx/tests/unit/test_command_kit/test_properties.py`
    - `# Feature: claude-global-command-kit, Property 2: OS-specific venv path selection`
    - Extract `resolve_venv_python(platform: str, v8_root: Path) -> Path` as a pure helper in the test module
    - `@given(st.text())`: for `"win32"` assert result ends with `.venv/Scripts/python.exe`; for all others assert ends with `.venv/bin/python`
    - **Validates: Requirements 5.1, 5.3**

  - [x] 4.4 Write property test for Property 3 — V8_Root is home-relative
    - File: `v8_md_to_xlsx/tests/unit/test_command_kit/test_properties.py`
    - `# Feature: claude-global-command-kit, Property 3: V8_Root resolution is home-relative`
    - Extract `resolve_v8_root(home: Path) -> Path` as a pure helper
    - `@given(st.builds(Path, st.text(min_size=1).filter(...)))`: assert result equals `home / ".claude" / "v8_md_to_xlsx"`
    - **Validates: Requirements 2.3, 3.5**

  - [x] 4.5 Write property test for Property 4 — batch processes all files regardless of failures
    - File: `v8_md_to_xlsx/tests/unit/test_command_kit/test_properties.py`
    - `# Feature: claude-global-command-kit, Property 4: Batch processes all files regardless of individual failures`
    - Extract `simulate_batch(files: list[tuple[str, bool]]) -> tuple[list, list]` as a pure helper
    - `@given(st.lists(st.tuples(st.text(min_size=1), st.booleans())))`: assert `len(succeeded) + len(failed) == len(input_files)`
    - **Validates: Requirements 4.6, 4.8, 4.9**

  - [x] 4.6 Write property test for Property 5 — CLI invocation uses resolved absolute paths
    - File: `v8_md_to_xlsx/tests/unit/test_command_kit/test_properties.py`
    - `# Feature: claude-global-command-kit, Property 5: CLI invocation uses resolved absolute paths`
    - Extract `build_cli_invocation(python: str, cli_path: Path, spec_path: Path, out_path: Path) -> str` as a pure helper
    - `@given(...)`: assert result contains `str(cli_path)`, `str(spec_path)`, `str(out_path)`, and does not contain `"~"`
    - **Validates: Requirements 3.5**

  - [x] 4.7 Write unit tests for command file content invariants
    - File: `v8_md_to_xlsx/tests/unit/test_command_kit/test_command_content.py`
    - `v8-generate.md`: assert contains numbered list instruction, default output path formula `out/<stem>.xlsx`, V8_Root not-found error text, venv fallback warning text
    - `v8-batch.md`: assert contains confirmation step (`Proceed? (y/n)`), `[i/N] Processing:` progress format, `Batch cancelled.` text, `Batch complete:` summary format, V8_Root not-found error text, venv fallback warning text
    - _Requirements: 3.1, 3.4, 3.6, 3.7, 4.4, 4.5, 4.7, 4.8, 5.2_

- [x] 5. Final checkpoint — ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Properties 2–5 require small pure-function helpers extracted in the test file itself (no changes to production code)
- Property 1 reads the actual command files from disk — tests must be run from the `v8_md_to_xlsx/` directory or use `Path(__file__)` to locate the files
- The existing `v8_md_to_xlsx/.claude/commands/v8-xlsx/` folder is unaffected; the new files go directly under `commands/`
