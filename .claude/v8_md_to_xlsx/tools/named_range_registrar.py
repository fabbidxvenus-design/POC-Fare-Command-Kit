"""Register workbook-scoped Named Ranges from named-ranges-spec.yaml.

All addresses use absolute coordinates ($Col$Row) so openpyxl insert_rows()
does NOT shift them. Existing named ranges with the same name are replaced.
"""
from __future__ import annotations

from pathlib import Path

import yaml
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.workbook.workbook import Workbook

SKIP_KEYS = {"_meta"}


def load_spec(yaml_path: str | Path) -> dict[str, str]:
    """Load named-ranges-spec.yaml and flatten grouped NR entries.

    Returns: {NR_NAME: "Sheet!$A$1"} dict.
    """
    data = yaml.safe_load(Path(yaml_path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Spec YAML root must be a mapping")

    flat: dict[str, str] = {}
    for group_key, group_val in data.items():
        if group_key in SKIP_KEYS:
            continue
        if not isinstance(group_val, dict):
            continue
        for nr_name, ref in group_val.items():
            if not isinstance(ref, str):
                raise ValueError(f"Invalid ref for {nr_name}: {ref!r}")
            if not nr_name.startswith("NR_"):
                raise ValueError(f"NR name must start with 'NR_': {nr_name}")
            flat[nr_name] = ref
    return flat


def register_all(wb: Workbook, spec: dict[str, str]) -> list[str]:
    """Register every NR in spec as a workbook-scoped DefinedName.

    Replaces existing names with the same name. Returns list of registered names.
    """
    registered: list[str] = []
    for nr_name, ref in spec.items():
        # Remove existing with same name (avoids duplicate error)
        if nr_name in wb.defined_names:
            del wb.defined_names[nr_name]
        defined = DefinedName(name=nr_name, attr_text=ref)
        wb.defined_names[nr_name] = defined
        registered.append(nr_name)
    return registered


def verify_all_resolve(wb: Workbook, spec: dict[str, str]) -> list[str]:
    """Verify every NR resolves to a real cell. Returns list of unresolvable names."""
    unresolved: list[str] = []
    for nr_name, ref in spec.items():
        # ref format: "Sheet!$Col$Row"
        if "!" not in ref:
            unresolved.append(nr_name)
            continue
        sheet_name, coord_part = ref.split("!", 1)
        if sheet_name not in wb.sheetnames:
            unresolved.append(nr_name)
            continue
        # coord_part is like $A$5 or $A$5:$Z$30
        try:
            wb[sheet_name][coord_part.replace("$", "").split(":")[0]]
        except Exception:  # noqa: BLE001
            unresolved.append(nr_name)
    return unresolved
