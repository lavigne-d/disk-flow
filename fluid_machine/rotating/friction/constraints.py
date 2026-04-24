"""Resolvers and calculators for friction-turbine geometry.

`resolve_geometry` mirrors the sandewirm pattern: walks the geometry.json
field declarations in order, coerces input fields, and invokes each output
field's `calculator` dotted-path against the partially-resolved dict.
"""
from __future__ import annotations

import importlib
import json
from pathlib import Path
from typing import Any, Dict


_CONFIG_DIR = Path(__file__).parent / "configs"


def _load_spec(name: str) -> Dict[str, Any]:
    return json.loads((_CONFIG_DIR / name).read_text())


def _load_callable(dotted: str):
    mod_path, _, attr = dotted.rpartition(".")
    return getattr(importlib.import_module(mod_path), attr)


def _coerce(value: Any, type_str: str) -> Any:
    if type_str == "int":
        return int(value)
    return float(value)


def resolve_geometry(geom: Dict[str, Any]) -> Dict[str, Any]:
    """Resolve a flat geometry sample into the populated geometry payload.

    Input fields are passed through with type coercion; output fields are
    evaluated by their declared `calculator`. Returns only fields with
    `include: true`.
    """
    spec = _load_spec("geometry.json")
    resolved: Dict[str, Any] = {}
    for name, field in spec["fields"].items():
        if not field.get("include", True):
            continue
        role = field.get("role", "input")
        ftype = field.get("type", "float")
        if role == "input":
            resolved[name] = _coerce(geom[name], ftype)
        elif role == "output":
            calc = _load_callable(field["calculator"])
            resolved[name] = _coerce(calc(resolved), ftype)
    return resolved


def calc_housing_inner_radius(resolved: Dict[str, Any]) -> float:
    return resolved["disk_radius"] + resolved["wall_gap"]


def calc_total_axial_height(resolved: Dict[str, Any]) -> float:
    return 2.0 * resolved["disk_thickness"] + resolved["disk_gap"]
