# Normalized Sections

## Rule
Normalize headings and section structure before deep parsing.

## Why
- Reduces input variation so downstream parsers behave more predictably.

## How to apply
- Canonicalize headings/labels early.
- Extract section boundaries before table- or field-level parsing.
- Treat normalization as a separate step from semantic extraction.
