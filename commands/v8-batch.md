Generate XLSX files for ALL .md files in v8_md_to_xlsx/design-specs/ at once.

## Steps

### 0. Resolve paths and detect environment

```python
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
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
Will generate N XLSX files in parallel, max 6 processes -> <output_folder>/<ScreenName>/
  - DriverMaster-基本設計_v2.md -> DriverMaster/DriverMaster-基本設計_v2.xlsx
  - InvoiceRegistration-基本設計_v2.md -> InvoiceRegistration/InvoiceRegistration-基本設計_v2.xlsx
  ...
If screenshots are missing, auto-capture will write them to <output_folder>/<ScreenName>/screens/.
Proceed? (y/n)
```
If the user does not confirm, display `Batch cancelled.` and stop.

### 5. Build conversion jobs

For each `.md` file:
```python
jobs = []

for index, file in enumerate(files, start=1):
    stem = file.stem  # e.g. "DriverMaster-基本設計_v2"
    screen_name = stem.split("-基本設計")[0]
    screen_dir = screens_root / screen_name
    screen_output_dir = output_folder / screen_name
    xlsx_output_path = screen_output_dir / f"{stem}.xlsx"

    # Default behavior:
    # 1) If screenshots already exist in screens-v8/POC/<ScreenName>, use them.
    # 2) If not, run auto-capture. cli.py writes screenshots under
    #    <output_folder>/<ScreenName>/screens/ because --out is inside screen_output_dir.
    if screen_dir.exists() and any(screen_dir.glob("*.png")):
        screen_args = ["--screen-dir", str(screen_dir)]
        screen_mode = "existing screens"
    else:
        screen_args = ["--auto-capture"]
        screen_mode = "auto-capture"

    cmd = [
        python,
        str(cli_path),
        str(file),
        "--out",
        str(xlsx_output_path),
        *screen_args,
    ]

    jobs.append({
        "index": index,
        "total": len(files),
        "file": file,
        "stem": stem,
        "screen_name": screen_name,
        "screen_mode": screen_mode,
        "xlsx_output_path": xlsx_output_path,
        "cmd": cmd,
    })
```

### 6. Run conversions in parallel

Use up to 6 parallel processes:
Display each job with the progress format `[i/N] Processing: <filename>`.
```python
def run_job(job):
    print(f"[{job['index']}/{job['total']}] Processing: {job['file'].name}")
    print(f"  screens: {job['screen_mode']}")
    completed = subprocess.run(
        job["cmd"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return job, completed

succeeded = []
failed = []

with ThreadPoolExecutor(max_workers=6) as executor:
    future_to_job = {executor.submit(run_job, job): job for job in jobs}
    for future in as_completed(future_to_job):
        job, completed = future.result()
        if completed.returncode == 0:
            succeeded.append(job)
            print(f"  OK {job['screen_name']}/{job['stem']}.xlsx")
        else:
            failed.append((job, completed))
            print(f"  FAIL {job['file'].name} (exit code {completed.returncode})")
            if completed.stderr:
                print(completed.stderr)
```

If running as shell commands manually, each process is equivalent to:
- Existing screenshots:
  ```
  <python> <cli_path> "<design_specs_dir>/<file>" --out "<output_folder>/<screen_name>/<stem>.xlsx" --screen-dir "<screens_root>/<screen_name>"
  ```
- Missing screenshots:
  ```
  <python> <cli_path> "<design_specs_dir>/<file>" --out "<output_folder>/<screen_name>/<stem>.xlsx" --auto-capture
  ```

### 7. Final summary

```
Batch complete: S/N succeeded
  OK DriverMaster/DriverMaster-基本設計_v2.xlsx
  OK InvoiceRegistration/InvoiceRegistration-基本設計_v2.xlsx
  ...
Output folder: <output_folder>/
```
If any failed:
```
Failed (F/N):
  FAIL file.md - <error message>
```
