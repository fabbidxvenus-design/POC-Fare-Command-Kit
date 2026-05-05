Generate a single XLSX file from a design spec in v8_md_to_xlsx/design-specs/.

## Steps

### 0. Resolve paths and detect environment

```python
import sys
from pathlib import Path

_local = Path.cwd() / ".claude" / "v8_md_to_xlsx"
_global = Path.home() / ".claude" / "v8_md_to_xlsx"
v8_root = _local if _local.exists() else _global

cli_path         = v8_root / "cli.py"
design_specs_dir = v8_root / "design-specs"   # input specs (default, no user input)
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

### 2. List available design spec files

Find all `*.md` files in `design_specs_dir`. If none exist, display:
```
No design spec files found in design-specs/.
Add .md files to v8_md_to_xlsx/design-specs/ and try again.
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

### 5. Resolve screen-dir automatically (no user input)

```python
# Match by prefix before "-基本設計", e.g. "DriverMaster-基本設計_v2" → "DriverMaster"
screen_name = stem.split("-基本設計")[0]
screen_dir  = screens_root / screen_name
screen_dir_arg = f'--screen-dir "{screen_dir}"' if screen_dir.exists() else ""
```

### 6. Run the conversion

Execute:
```
<python> <cli_path> "<design_specs_dir>/<chosen_file>" --out "<output_path>" <screen_dir_arg>
```
All paths must be absolute strings (no `~`).

### 7. Report result

- If exit code is 0: display `✓ Done. Output: <output_path>`
- If exit code is non-zero: display `✗ Failed (exit code N)` followed by the captured error output.
