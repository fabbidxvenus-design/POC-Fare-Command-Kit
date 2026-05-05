# Standards Index

| Area | Standard | Description |
|------|----------|-------------|
| cli | [pipeline-stages](cli/pipeline-stages.md) | Keep parser/validator/injector/post-validator/renderer-RRI stages explicit for easier debugging. |
| cli | [typed-cli-config](cli/typed-cli-config.md) | Use argparse with typed config objects to keep entrypoints extensible and safer to wire. |
| cli | [windows-safe-paths](cli/windows-safe-paths.md) | Keep Unicode/path handling safe on Windows-oriented workflows. |
| injection | [named-ranges](injection/named-ranges.md) | Use named ranges as sheet anchors instead of hardcoded cell coordinates. |
| parsing | [focused-parsers](parsing/focused-parsers.md) | Split parsing by section/table concern instead of growing one parser monolith. |
| parsing | [normalized-sections](parsing/normalized-sections.md) | Normalize headings/sections before deeper parsing to reduce input variants. |
