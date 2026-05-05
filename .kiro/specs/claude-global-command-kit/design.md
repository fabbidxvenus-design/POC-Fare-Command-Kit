# Design Document: claude-global-command-kit

## Overview

The Claude Global Command Kit packages the `v8_md_to_xlsx` project into `~/.claude/` and provides two Claude Code slash commands — `/v8-generate` and `/v8-batch` — as `.md` instruction files. Once deployed, users can invoke these commands from any Claude Code session without remembering CLI syntax or managing paths manually.

Claude Code slash commands are plain `.md` files placed in `~/.claude/commands/`. When a user types `/v8-generate`, Claude reads the corresponding `.md` file and follows the instructions written inside it — running shell commands, prompting the user, and reporting results. The command files contain no executable code; they are natural-language instruction scripts for Claude.

### Goals

- Zero-config portability: zip `~/.claude/`, copy to another machine, unzip and run
- Cross-platform: Windows (`%USERPROFILE%\.claude\`), macOS and Linux (`~/.claude/`)
- No hardcoded absolute paths in any command file
- Correct Python interpreter selection (venv-first, system fallback)

---

## Architecture

```
~/.claude/
├── commands/
│   ├── v8-generate.md        ← slash command: single file generation
│   └── v8-batch.md           ← slash command: batch generation
└── v8_md_to_xlsx/            ← full project copy
    ├── cli.py
    ├── .venv/                ← virtual environment (created on target machine)
    ├── design-specs/         ← user places .md design specs here
    ├── out/                  ← default output directory
    ├── docs-template/
    │   └── template.xlsx
    ├── injector/
    ├── models/
    ├── parser/
    ├── renderer/
    └── rri/
```

### How slash commands work

```
User types /v8-generate
        │
        ▼
Claude Code reads ~/.claude/commands/v8-generate.md
        │
        ▼
Claude follows the instructions in the file:
  - resolves V8_Root = Path.home() / ".claude" / "v8_md_to_xlsx"
  - detects OS → selects venv interpreter path
  - lists design-specs/*.md
  - prompts user for selection and output path
  - runs: <python> cli.py "design-specs/file.md" --out "out/file.xlsx"
  - reports result
```

### Deployment flow

A setup script (`setup.sh` / `setup.ps1`) or manual copy places the project under `~/.claude/v8_md_to_xlsx/` and the two command files under `~/.claude/commands/`. After that, no further configuration is needed.

---

## Components and Interfaces

### 1. `~/.claude/commands/v8-generate.md`

An instruction file for Claude. It tells Claude to:

1. Resolve `V8_Root` at runtime via `pathlib.Path.home() / ".claude" / "v8_md_to_xlsx"`
2. Detect OS and select the correct Python interpreter
3. Verify `V8_Root` exists; abort with a clear error if not
4. List `design-specs/*.md` as a numbered menu
5. Prompt for file selection and output path (default: `out/<stem>.xlsx`)
6. Execute the CLI with resolved absolute paths
7. Report success or failure

### 2. `~/.claude/commands/v8-batch.md`

An instruction file for Claude. It tells Claude to:

1. Resolve `V8_Root` and detect OS (same as generate)
2. Verify `V8_Root` exists; abort with a clear error if not
3. List all `design-specs/*.md` files
4. Prompt for output folder (default: `out/`)
5. Show a confirmation summary and require explicit user confirmation
6. Process each file sequentially, printing `[i/N] Processing: filename.md`
7. Continue on individual failures; collect all results
8. Print a final summary: `Batch complete: S/N succeeded` with a list of any failures

### 3. Python interpreter detection logic

Both command files contain the same OS detection block instructing Claude to:

```
1. Detect OS:
   - If sys.platform == "win32" → Windows
   - Otherwise → Mac/Linux

2. Set venv_python:
   - Windows: V8_Root / ".venv" / "Scripts" / "python.exe"
   - Mac/Linux: V8_Root / ".venv" / "bin" / "python"

3. Check if venv_python exists:
   - If yes → use venv_python as the interpreter
   - If no  → warn "venv not found, falling back to system python"
              use "python3" (Mac/Linux) or "python" (Windows)
```

### 4. Setup script

A cross-platform setup script handles deployment:

- `setup.sh` (Mac/Linux): copies project to `~/.claude/v8_md_to_xlsx/`, copies command files to `~/.claude/commands/`, creates `design-specs/` and `out/` directories
- `setup.ps1` (Windows PowerShell): same operations using Windows paths

The scripts are idempotent — running them multiple times is safe.

---

## Data Models

### Command file template variables

Both command files use these runtime-resolved values (not hardcoded):

| Variable | Resolution | Example (Mac) | Example (Windows) |
|---|---|---|---|
| `V8_Root` | `Path.home() / ".claude" / "v8_md_to_xlsx"` | `/Users/alice/.claude/v8_md_to_xlsx` | `C:\Users\alice\.claude\v8_md_to_xlsx` |
| `venv_python` | OS-dependent path under `V8_Root/.venv/` | `V8_Root/.venv/bin/python` | `V8_Root\.venv\Scripts\python.exe` |
| `design_specs_dir` | `V8_Root / "design-specs"` | `/Users/alice/.claude/v8_md_to_xlsx/design-specs` | `C:\Users\alice\.claude\v8_md_to_xlsx\design-specs` |
| `out_dir` | `V8_Root / "out"` | `/Users/alice/.claude/v8_md_to_xlsx/out` | `C:\Users\alice\.claude\v8_md_to_xlsx\out` |
| `cli_path` | `V8_Root / "cli.py"` | `/Users/alice/.claude/v8_md_to_xlsx/cli.py` | `C:\Users\alice\.claude\v8_md_to_xlsx\cli.py` |

### CLI invocation pattern

```
<venv_python> <cli_path> "<design_specs_dir>/<filename>" --out "<output_path>"
```

All paths are absolute strings resolved at runtime. No `~` in the actual shell command (expanded before passing to subprocess).

### Batch run state

During a batch run, Claude tracks:

```
total_files: int
processed: int
succeeded: list[str]   # filenames
failed: list[tuple[str, str]]  # (filename, error_message)
```

---

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: No hardcoded absolute paths in command files

*For any* command file in the kit, scanning its content should find no hardcoded absolute paths (no patterns matching `/Users/...`, `/home/...`, `C:\Users\...`, or any other OS-specific absolute path prefix).

**Validates: Requirements 1.5, 2.1**

### Property 2: OS-specific venv path selection

*For any* OS identifier (`"win32"`, `"darwin"`, `"linux"`), the interpreter selection logic should return a path ending in `.venv/Scripts/python.exe` for Windows and `.venv/bin/python` for all other platforms.

**Validates: Requirements 5.1, 5.3**

### Property 3: V8_Root resolution is home-relative

*For any* home directory value returned by `Path.home()`, the resolved `V8_Root` should equal `home / ".claude" / "v8_md_to_xlsx"` — never an absolute path constructed from a different base.

**Validates: Requirements 2.3, 3.5**

### Property 4: Batch processes all files regardless of individual failures

*For any* list of N design spec files where some subset fail, the batch command should invoke the CLI exactly N times — one per file — and the final summary count (succeeded + failed) should equal N.

**Validates: Requirements 4.6, 4.8, 4.9**

### Property 5: CLI invocation uses resolved absolute paths

*For any* selected design spec filename and output path, the CLI invocation string should contain the absolute path to `cli.py` (derived from `V8_Root`) and the absolute path to the design spec file — never a relative path or `~`-prefixed path.

**Validates: Requirements 3.5**

---

## Error Handling

| Condition | Behavior |
|---|---|
| `V8_Root` directory does not exist | Display: `Error: ~/.claude/v8_md_to_xlsx/ not found. Run the setup script first.` Stop execution. |
| `design-specs/` is empty (no `.md` files) | Display: `No design spec files found in design-specs/. Add .md files and try again.` Stop execution. |
| venv interpreter not found | Display: `Warning: .venv not found. Falling back to system python.` Continue with system interpreter. |
| CLI exits with non-zero code | Display: `✗ <filename> (exit code N)` followed by captured stderr. For batch: continue to next file. |
| User cancels batch confirmation | Display: `Batch cancelled.` Stop execution cleanly. |

---

## Testing Strategy

### PBT applicability assessment

This feature consists of two `.md` instruction files and a setup script. The primary testable logic is:

1. **Path construction logic** — pure functions that take OS/home as input and produce paths
2. **Command file content invariants** — structural properties of the generated files
3. **Batch processing logic** — sequential execution with failure isolation

PBT is appropriate for the path construction and batch processing logic (Properties 1–5 above). The command file content itself is static text, so structural properties are verified by parsing the file content.

### Property-based tests

Use **Hypothesis** (Python) for all property tests. Minimum 100 iterations per test.

Each test is tagged: `# Feature: claude-global-command-kit, Property N: <property_text>`

**Property 1 test** — Parse both `.md` command files and assert no line matches the regex `^(/Users|/home/|C:\\Users|/root)`. Run against any generated variant of the files.

**Property 2 test** — Generate arbitrary `sys.platform` strings. For `"win32"`, assert the returned path ends with `.venv/Scripts/python.exe`. For all others, assert it ends with `.venv/bin/python`.

**Property 3 test** — Generate arbitrary `Path` objects as mock home directories. Assert `resolve_v8_root(home) == home / ".claude" / "v8_md_to_xlsx"`.

**Property 4 test** — Generate lists of (filename, success/failure) pairs. Simulate batch execution. Assert `len(succeeded) + len(failed) == len(input_files)` for all inputs.

**Property 5 test** — Generate arbitrary filenames and output paths. Assert the constructed CLI invocation string contains the absolute `cli_path` and absolute design spec path, with no `~` characters.

### Unit tests

- Verify `v8-generate.md` contains the numbered list instruction
- Verify `v8-generate.md` contains the default output path formula (`out/<stem>.xlsx`)
- Verify `v8-batch.md` contains the confirmation step
- Verify `v8-batch.md` contains the `[i/N] Processing:` progress format
- Verify both command files contain the `V8_Root` not-found error instruction
- Verify both command files contain the venv fallback instruction
- Verify setup scripts create the expected directory structure

### Integration / smoke tests

- After running `setup.sh` / `setup.ps1`, assert all expected paths exist under `~/.claude/`
- Assert `~/.claude/commands/v8-generate.md` and `~/.claude/commands/v8-batch.md` are present
- Assert `~/.claude/v8_md_to_xlsx/cli.py` is present and executable


---

## Appendix A: Exact content of `v8-generate.md`

```markdown
Generate a single XLSX file from a design spec in ~/.claude/v8_md_to_xlsx/design-specs/.

## Steps

### 0. Resolve paths and detect environment

Run this Python snippet to resolve all paths at runtime:

```python
import sys
from pathlib import Path

v8_root = Path.home() / ".claude" / "v8_md_to_xlsx"
cli_path = v8_root / "cli.py"
design_specs_dir = v8_root / "design-specs"
out_dir = v8_root / "out"

# OS-specific venv interpreter
if sys.platform == "win32":
    venv_python = v8_root / ".venv" / "Scripts" / "python.exe"
else:
    venv_python = v8_root / ".venv" / "bin" / "python"

# Select interpreter
if venv_python.exists():
    python = str(venv_python)
else:
    print("Warning: .venv not found. Falling back to system python.")
    python = "python3" if sys.platform != "win32" else "python"
```

### 1. Verify V8_Root exists

If `v8_root` does not exist, display:
```
Error: ~/.claude/v8_md_to_xlsx/ not found.
Run the setup script first:
  Mac/Linux: bash ~/.claude/v8_md_to_xlsx/setup.sh
  Windows:   powershell ~/.claude/v8_md_to_xlsx/setup.ps1
```
Then stop.

### 2. List available design spec files

Find all `*.md` files in `design_specs_dir`. If none exist, display:
```
No design spec files found in design-specs/.
Add .md files to ~/.claude/v8_md_to_xlsx/design-specs/ and try again.
```
Then stop.

Display as a numbered list:
```
Available design specs:
1. DriverMaster-基本設計_v2.md
2. InvoiceRegistration-基本設計_v2.md
...
```

### 3. Ask user to pick a file

Ask: "Which file do you want to generate? (enter number or filename)"

### 4. Ask user for output path

Ask: "Output path for the XLSX? (default: `<out_dir>/<stem>.xlsx`)"
If the user presses Enter or says "default", use `out_dir / (stem + ".xlsx")`.

### 5. Run the conversion

Execute:
```
<python> <cli_path> "<design_specs_dir>/<chosen_file>" --out "<output_path>"
```
All paths must be absolute strings (no `~`).

### 6. Report result

- If exit code is 0: display `✓ Done. Output: <output_path>`
- If exit code is non-zero: display `✗ Failed (exit code N)` followed by the captured error output.
```

---

## Appendix B: Exact content of `v8-batch.md`

```markdown
Generate XLSX files for ALL .md files in ~/.claude/v8_md_to_xlsx/design-specs/ at once.

## Steps

### 0. Resolve paths and detect environment

Run this Python snippet to resolve all paths at runtime:

```python
import sys
from pathlib import Path

v8_root = Path.home() / ".claude" / "v8_md_to_xlsx"
cli_path = v8_root / "cli.py"
design_specs_dir = v8_root / "design-specs"
out_dir = v8_root / "out"

# OS-specific venv interpreter
if sys.platform == "win32":
    venv_python = v8_root / ".venv" / "Scripts" / "python.exe"
else:
    venv_python = v8_root / ".venv" / "bin" / "python"

# Select interpreter
if venv_python.exists():
    python = str(venv_python)
else:
    print("Warning: .venv not found. Falling back to system python.")
    python = "python3" if sys.platform != "win32" else "python"
```

### 1. Verify V8_Root exists

If `v8_root` does not exist, display:
```
Error: ~/.claude/v8_md_to_xlsx/ not found.
Run the setup script first:
  Mac/Linux: bash ~/.claude/v8_md_to_xlsx/setup.sh
  Windows:   powershell ~/.claude/v8_md_to_xlsx/setup.ps1
```
Then stop.

### 2. List all design spec files

Find all `*.md` files in `design_specs_dir`. If none exist, display:
```
No design spec files found in design-specs/.
Add .md files to ~/.claude/v8_md_to_xlsx/design-specs/ and try again.
```
Then stop.

List the files so the user can see what will be processed.

### 3. Ask user for output folder

Ask: "Output folder for all XLSX files? (default: `<out_dir>/`)"
If the user presses Enter or says "default", use `out_dir`.

### 4. Confirm before running

Show a summary:
```
Will generate N XLSX files → <output_folder>/
  • file1.md  →  file1.xlsx
  • file2.md  →  file2.xlsx
  ...
Proceed? (y/n)
```
If the user does not confirm (anything other than `y` or `yes`), display `Batch cancelled.` and stop.

### 5. Run conversions sequentially

For each `.md` file (index i, total N):
1. Display: `[i/N] Processing: <filename>`
2. Execute: `<python> <cli_path> "<design_specs_dir>/<file>" --out "<output_folder>/<stem>.xlsx"`
3. If exit code is 0: record success, display `  ✓ <filename>`
4. If exit code is non-zero: record failure with error message, display `  ✗ <filename> (exit code N)`, then continue to next file.

### 6. Final summary

Display:
```
Batch complete: S/N succeeded
  ✓ file1.xlsx
  ✓ file2.xlsx
  ...
Output folder: <output_folder>/
```
If any failed:
```
Failed (F/N):
  ✗ file3.md — <error message>
```
```

---

## Appendix C: Setup scripts

### `setup.sh` (Mac/Linux)

```bash
#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CLAUDE_DIR="$HOME/.claude"
TARGET="$CLAUDE_DIR/v8_md_to_xlsx"
COMMANDS_DIR="$CLAUDE_DIR/commands"

echo "Setting up Claude Global Command Kit..."

# Create directories
mkdir -p "$TARGET"
mkdir -p "$TARGET/design-specs"
mkdir -p "$TARGET/out"
mkdir -p "$COMMANDS_DIR"

# Copy project files (excluding .venv, __pycache__, .git)
rsync -av --exclude='.venv' --exclude='__pycache__' --exclude='.git' \
  --exclude='design-specs' --exclude='out' \
  "$SCRIPT_DIR/" "$TARGET/"

# Copy slash commands
cp "$SCRIPT_DIR/.claude/commands/v8-generate.md" "$COMMANDS_DIR/v8-generate.md"
cp "$SCRIPT_DIR/.claude/commands/v8-batch.md" "$COMMANDS_DIR/v8-batch.md"

echo "Done. Kit installed at $TARGET"
echo "Slash commands: $COMMANDS_DIR/v8-generate.md, $COMMANDS_DIR/v8-batch.md"
echo ""
echo "Next: create a venv and install dependencies:"
echo "  cd $TARGET && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt"
```

### `setup.ps1` (Windows PowerShell)

```powershell
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ClaudeDir = Join-Path $env:USERPROFILE ".claude"
$Target = Join-Path $ClaudeDir "v8_md_to_xlsx"
$CommandsDir = Join-Path $ClaudeDir "commands"

Write-Host "Setting up Claude Global Command Kit..."

# Create directories
New-Item -ItemType Directory -Force -Path $Target | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $Target "design-specs") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $Target "out") | Out-Null
New-Item -ItemType Directory -Force -Path $CommandsDir | Out-Null

# Copy project files (excluding .venv, __pycache__, .git, design-specs, out)
$exclude = @('.venv', '__pycache__', '.git', 'design-specs', 'out')
Get-ChildItem -Path $ScriptDir | Where-Object { $_.Name -notin $exclude } | ForEach-Object {
    Copy-Item -Path $_.FullName -Destination $Target -Recurse -Force
}

# Copy slash commands
Copy-Item (Join-Path $ScriptDir ".claude\commands\v8-generate.md") (Join-Path $CommandsDir "v8-generate.md") -Force
Copy-Item (Join-Path $ScriptDir ".claude\commands\v8-batch.md") (Join-Path $CommandsDir "v8-batch.md") -Force

Write-Host "Done. Kit installed at $Target"
Write-Host "Slash commands: $CommandsDir\v8-generate.md, $CommandsDir\v8-batch.md"
Write-Host ""
Write-Host "Next: create a venv and install dependencies:"
Write-Host "  cd $Target; python -m venv .venv; .venv\Scripts\pip install -r requirements.txt"
```
