# Focused Parsers

## Rule
Keep parsers small and scoped by section or table type instead of building a single parser monolith.

## Why
- Makes parsing code easier to maintain.

## How to apply
- Add a dedicated parser module when a section has distinct extraction rules.
- Share only normalization/helpers that are truly common.
- Avoid giant conditional dispatch blocks that mix unrelated parsing rules.
