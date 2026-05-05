# Windows-safe Paths

## Rule
Preserve Windows-safe path and Unicode handling in CLI-facing code.

## Why
- The workflow runs in mixed environments and regularly touches Windows paths.
- It also reduces hard-to-diagnose file and encoding failures.

## How to apply
- Prefer `pathlib.Path` over manual path concatenation.
- Reconfigure stdout/stderr for UTF-8 when needed at the CLI boundary.
- Test file flows with Windows-style paths and non-ASCII filenames when changing entrypoints.
