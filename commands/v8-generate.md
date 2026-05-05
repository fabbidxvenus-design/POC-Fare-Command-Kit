Generate a single XLSX file from a design spec in v8_md_to_xlsx/design-specs/.

## Steps

### 0. Resolve paths and detect environment

```python
import sys
from pathlib import Path

_local = Path.cwd() / ".claude" / "v8_md_to_xlsx"
_global = Path.home() / ".claude" / "v8_md_to_xlsx"
v8_root = _local if _local.exists() else _global

cli_path          = v8_root / "cli.py"
design_specs_dir = v8_root / "design-specs"        # input specs (default, no user input)
screens_root     = v8_root / "screens-v8" / "POC"  # existing input images
out_dir          = v8_root / "out"

if sys.platform == "win32":
    venv_python = v8_root / ".venv" / "Scripts" / "python.exe"
else:
    venv_python = v8_root / ".venv" / "bin" / "python"

if venv_python.exists():
    python = str(venv_python)
else:
    print("Warning: venv python not found; falling back to system Python.")
    python = "python" if sys.platform == "win32" else "python3"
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

### 4. Resolve screen name and ask user for output path

```python
stem = chosen_file.stem
screen_name = stem.split("-基本設計")[0]
screen_output_dir = out_dir / screen_name
default_output_path = screen_output_dir / (stem + ".xlsx")
```

Ask: "Output path for the XLSX? (default: `<out_dir>/<screen_name>/<stem>.xlsx`)"
If the user presses Enter or says "default", use `default_output_path`.

### 5. Resolve screenshots automatically (no user input)

```python
screen_dir = screens_root / screen_name

# Default behavior:
# 1) If screenshots already exist in screens-v8/POC/<ScreenName>, use them.
# 2) If not, run auto-capture. cli.py writes screenshots under
#    <output_path.parent>/screens/.
if screen_dir.exists() and any(screen_dir.glob("*.png")):
    screen_args = ["--screen-dir", str(screen_dir)]
    screen_mode = "existing screens"
else:
    screen_args = ["--auto-capture"]
    screen_mode = "auto-capture"
```

### 6. Run the conversion

Execute:
```python
cmd = [
    python,
    str(cli_path),
    str(design_specs_dir / chosen_file),
    "--out",
    str(output_path),
    *screen_args,
]
```

If running as a shell command, the equivalent is:
- Existing screenshots:
  ```
  <python> <cli_path> "<design_specs_dir>/<chosen_file>" --out "<output_path>" --screen-dir "<screens_root>/<screen_name>"
  ```
- Missing screenshots:
  ```
  <python> <cli_path> "<design_specs_dir>/<chosen_file>" --out "<output_path>" --auto-capture
  ```

All paths must be absolute strings (no `~`).

### 7. Report result

- If exit code is 0: display `OK. Output: <output_path>`
- If exit code is non-zero: display `FAIL (exit code N)` followed by the captured error output.
