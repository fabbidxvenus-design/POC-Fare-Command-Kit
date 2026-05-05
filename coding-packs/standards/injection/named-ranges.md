# Named Ranges

## Rule
Use named ranges as workbook anchors instead of hardcoded cell coordinates.

## Why
- Template layout changes are less likely to break writer logic.

## How to apply
- Resolve anchors from workbook metadata first.
- Keep coordinate math localized to named-range resolution helpers.
- Do not spread literal cell addresses across multiple writers unless there is no named-range alternative.
