# Requirements Document

## Introduction

Feature này đóng gói toàn bộ project `v8_md_to_xlsx` vào thư mục `~/.claude/` để có thể zip và copy sang máy khác chạy POC ngay lập tức. Đồng thời tạo hai Claude Code slash commands (`/v8-generate` và `/v8-batch`) dưới dạng file `.md` trong `~/.claude/commands/` để người dùng có thể gọi tool trực tiếp từ Claude Code mà không cần nhớ cú pháp CLI.

## Glossary

- **Command_Kit**: Bộ gồm thư mục `~/.claude/v8_md_to_xlsx/` và các file command trong `~/.claude/commands/`
- **Slash_Command**: File `.md` đặt trong `~/.claude/commands/` được Claude Code nhận diện là lệnh `/tên-file`
- **Design_Spec**: File `.md` chứa thiết kế màn hình, đặt trong `~/.claude/v8_md_to_xlsx/design-specs/`
- **CLI**: File `~/.claude/v8_md_to_xlsx/cli.py` — entry point Python để sinh file XLSX
- **Output_Dir**: Thư mục chứa file XLSX đầu ra, mặc định là `~/.claude/v8_md_to_xlsx/out/`
- **V8_Root**: Đường dẫn tuyệt đối đến `~/.claude/v8_md_to_xlsx/`, được resolve tại runtime theo OS
- **Batch_Run**: Quá trình sinh XLSX cho tất cả Design_Spec trong một lần chạy

---

## Requirements

### Requirement 1: Cấu trúc thư mục Command Kit

**User Story:** As a developer, I want the entire v8_md_to_xlsx project packaged under `~/.claude/`, so that I can zip and copy the folder to another machine and run POC immediately without additional setup.

#### Acceptance Criteria

1. THE Command_Kit SHALL place all Python source files under `~/.claude/v8_md_to_xlsx/` mirroring the original project structure (`cli.py`, `injector/`, `docs-template/`, `rri/`, `models/`, `parser/`, `renderer/`).
2. THE Command_Kit SHALL include a `~/.claude/v8_md_to_xlsx/design-specs/` directory as the designated location for Design_Spec files.
3. THE Command_Kit SHALL include a `~/.claude/v8_md_to_xlsx/out/` directory as the default Output_Dir.
4. THE Command_Kit SHALL place slash command files at `~/.claude/commands/v8-generate.md` and `~/.claude/commands/v8-batch.md`.
5. WHEN the Command_Kit is zipped and extracted on another machine, THE CLI SHALL be executable without modifying any hardcoded paths inside the command files.

---

### Requirement 2: Cross-platform path resolution

**User Story:** As a developer using Windows, macOS, or Linux, I want the slash commands to resolve `~/.claude/` correctly on my OS, so that the commands work without manual path editing.

#### Acceptance Criteria

1. THE Slash_Command SHALL use `~` notation for all path references so that the shell or Claude Code expands it to the correct home directory on each OS.
2. WHEN running on Windows, THE Slash_Command SHALL be compatible with both `%USERPROFILE%\.claude\` and `~\.claude\` path formats.
3. THE Slash_Command SHALL instruct Claude to resolve V8_Root at runtime using Python's `pathlib.Path.home()` rather than embedding an absolute path.
4. IF the `~/.claude/v8_md_to_xlsx/` directory does not exist, THEN THE Slash_Command SHALL display a clear error message indicating the missing path and stop execution.

---

### Requirement 3: `/v8-generate` — Single file generation command

**User Story:** As a developer, I want a `/v8-generate` slash command that guides me through selecting a design spec and output path, so that I can generate a single XLSX file interactively without remembering CLI syntax.

#### Acceptance Criteria

1. WHEN `/v8-generate` is invoked, THE Slash_Command SHALL list all `.md` files found in `~/.claude/v8_md_to_xlsx/design-specs/` as a numbered list.
2. IF no `.md` files exist in the design-specs directory, THEN THE Slash_Command SHALL display a message indicating the directory is empty and stop execution.
3. WHEN the file list is displayed, THE Slash_Command SHALL prompt the user to enter the number corresponding to the desired Design_Spec.
4. WHEN the user selects a file, THE Slash_Command SHALL prompt for an output path with the default value `~/.claude/v8_md_to_xlsx/out/<stem>.xlsx` where `<stem>` is the filename without extension.
5. WHEN the user confirms or provides an output path, THE Slash_Command SHALL execute `python ~/.claude/v8_md_to_xlsx/cli.py "<design-specs/filename>" --out "<output_path>"` using the resolved absolute paths.
6. WHEN the CLI exits with code 0, THE Slash_Command SHALL report success and display the output file path.
7. IF the CLI exits with a non-zero code, THEN THE Slash_Command SHALL report failure and display the error output from the CLI.

---

### Requirement 4: `/v8-batch` — Batch generation command

**User Story:** As a developer, I want a `/v8-batch` slash command that generates XLSX files for all design specs in one run, so that I can regenerate all outputs after making changes to the template or specs.

#### Acceptance Criteria

1. WHEN `/v8-batch` is invoked, THE Slash_Command SHALL list all `.md` files found in `~/.claude/v8_md_to_xlsx/design-specs/`.
2. IF no `.md` files exist in the design-specs directory, THEN THE Slash_Command SHALL display a message indicating the directory is empty and stop execution.
3. WHEN the file list is displayed, THE Slash_Command SHALL prompt the user for an output folder with the default value `~/.claude/v8_md_to_xlsx/out/`.
4. WHEN the user confirms or provides an output folder, THE Slash_Command SHALL display a confirmation summary listing all files to be processed and the output folder, then ask the user to confirm before proceeding.
5. IF the user does not confirm, THEN THE Slash_Command SHALL cancel the batch run and display a cancellation message.
6. WHEN the user confirms, THE Slash_Command SHALL process each Design_Spec sequentially by calling `python ~/.claude/v8_md_to_xlsx/cli.py "<file>" --out "<output_folder>/<stem>.xlsx"`.
7. WHILE processing each file, THE Slash_Command SHALL display the current file name and its index (e.g., `[1/6] Processing: filename.md`).
8. WHEN all files have been processed, THE Slash_Command SHALL display a final summary showing the count of successful and failed generations, and list any failed files by name.
9. IF any individual file generation fails, THEN THE Slash_Command SHALL continue processing remaining files and include the failure in the final summary.

---

### Requirement 5: Python virtual environment handling

**User Story:** As a developer, I want the slash commands to use the correct Python interpreter from the project's virtual environment, so that all dependencies are available without manual activation.

#### Acceptance Criteria

1. THE Slash_Command SHALL prefer the Python interpreter at `~/.claude/v8_md_to_xlsx/.venv/bin/python` (Mac/Linux) or `~/.claude/v8_md_to_xlsx/.venv/Scripts/python.exe` (Windows) when invoking the CLI.
2. IF the virtual environment interpreter does not exist at the expected path, THEN THE Slash_Command SHALL fall back to the system `python` or `python3` command and display a warning.
3. THE Slash_Command SHALL instruct Claude to detect the OS and select the appropriate venv interpreter path automatically.
