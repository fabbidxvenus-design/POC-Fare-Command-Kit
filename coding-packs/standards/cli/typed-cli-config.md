# Typed CLI Config

## Rule
Use `argparse` for CLI parsing, then pass a typed config object into the pipeline instead of threading raw args through many modules.

## Why
- Keeps entrypoints easy to extend when new flags or flows are added.
- Reduces wiring mistakes as the pipeline grows.

## How to apply
- Parse command-line flags once at the boundary.
- Convert raw args into a typed config object before orchestration.
- Downstream modules should depend on explicit config fields, not on `argparse.Namespace`.
