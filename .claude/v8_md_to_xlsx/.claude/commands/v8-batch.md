Generate XLSX files for ALL .md files in v8_md_to_xlsx/design-specs/ at once.

## Steps

### 0. Resolve paths and detect environment

```python
import sys
from pathlib import Path

_local = Path.cwd() / ".claude" / "v8_md_to_xlsx"
_global = Path.home() / ".claude" / "v8_md_to_xlsx"
v8_root = _local if _local.exists() else _global

cli_path         = v8_root / "cli.py"
design_specs_dir = v8_root / "design-specs"        # input specs (default, no user input)
screens_root     = v8_root / "screens-v8" / "POC"  # input images (default, no user input)
out_dir          = v8_root / "out"

if sys.platform == "win32":
    venv_python = v8_root / ".venv" / "Scripts" / "python.exe"
else:
    venv_python = v8_root / ".venv" / "bin" / "python"

python = str(venv_python) if venv_python.exists() else ("python" if sys.platform == "win32" else "python3")
```

### 1. Verify v8_root exists

If neither local nor global `v8_root` exists, display:
```
Error: v8_md_to_xlsx not found in .claude/ (local) or ~/.claude/ (global).
Run the setup script first:
  Mac/Linux: bash setup.sh
  Windows:   powershell setup.ps1
```
Then stop.

### 2. List all design spec files

Find all `*.md` files in `design_specs_dir`. If none exist, display:
```
No design spec files found in design-specs/.
Add .md files to v8_md_to_xlsx/design-specs/ and try again.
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
  • DriverMaster-基本設計_v2.md       →  DriverMaster-基本設計_v2.xlsx
  • InvoiceRegistration-基本設計_v2.md →  InvoiceRegistration-基本設計_v2.xlsx
  ...
Proceed? (y/n)
```
If the user does not confirm, display `Batch cancelled.` and stop.

### 5. Run conversions sequentially

For each `.md` file (index i, total N):
1. Display: `[i/N] Processing: <filename>`
2. Resolve screen-dir automatically (no user input):
   ```python
   stem = file.stem  # e.g. "DriverMaster-基本設計_v2"
   screen_name = stem.split("-基本設計")[0]
   screen_dir  = screens_root / screen_name
   screen_dir_arg = f'--screen-dir "{screen_dir}"' if screen_dir.exists() else ""
   ```
3. Execute: `<python> <cli_path> "<design_specs_dir>/<file>" --out "<output_folder>/<stem>.xlsx" <screen_dir_arg>`
4. If exit code is 0: record success, display `  ✓ <stem>.xlsx`
5. If exit code is non-zero: record failure, display `  ✗ <filename> (exit code N)`, continue to next file.

### 6. Final summary

```
Batch complete: S/N succeeded
  ✓ DriverMaster-基本設計_v2.xlsx
  ✓ InvoiceRegistration-基本設計_v2.xlsx
  ...
Output folder: <output_folder>/
```
If any failed:
```
Failed (F/N):
  ✗ file.md — <error message>
```
