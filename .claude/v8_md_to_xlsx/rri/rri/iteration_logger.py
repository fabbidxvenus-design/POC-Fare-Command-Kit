"""Iteration logger — dump RRI state to disk for debugging + replay."""
from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any


def _json_default(obj: Any) -> Any:
    if is_dataclass(obj) and not isinstance(obj, type):
        return asdict(obj)
    if isinstance(obj, Path):
        return str(obj)
    return str(obj)


def dump_iteration_state(
    log_dir: Path,
    iter_index: int,
    state: dict[str, Any],
) -> Path:
    """Write one iteration's state as JSON. Returns the log file path."""
    log_dir.mkdir(parents=True, exist_ok=True)
    path = log_dir / f"iter_{iter_index:02d}.json"
    path.write_text(
        json.dumps(state, default=_json_default, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return path
