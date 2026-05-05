"""Fixture loader helpers — re-used across tests.

Keeps conftest.py thin; heavy JSON parsing and schema shape checks live here.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_json(path: Path) -> dict[str, Any]:
    """Load a JSON file. Raises FileNotFoundError if missing."""
    if not path.exists():
        raise FileNotFoundError(path)
    return json.loads(path.read_text(encoding="utf-8"))


def load_md(path: Path) -> str:
    """Load an MD file, stripping BOM and normalizing line endings to \\n."""
    if not path.exists():
        raise FileNotFoundError(path)
    text = path.read_text(encoding="utf-8-sig")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def validate_sample_shape(expected_data: dict[str, Any]) -> list[str]:
    """Check expected-data.json has at minimum the top-level Document keys.

    Returns list of missing keys (empty = valid).
    """
    required_keys = {
        "schema_version",
        "cover",
        "revision",
        "layout",
        "item_list",
        "control",
        "transfer",
        "events",
        "validation",
        "function_spec",
        "behaviors",
        "sql",
        "impl_notes",
    }
    return sorted(required_keys - set(expected_data.keys()))
