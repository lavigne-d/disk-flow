"""Domain builder for the friction turbine component.

Renders the SALOME script template with geometry parameters, writes it
into the artifact directory, invokes SALOME headlessly, and returns the
absolute path of the produced MED mesh file.

The signature matches the sister project's `build_domain` contract; the
`materials` and `initial_temperature_K` arguments are accepted but unused
in the geometry-and-mesh-only build path so the handler can drop into the
registry unchanged once integration starts.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional

from jinja2 import Template

from .salome.runner import run_salome_script


_PKG_DIR = Path(__file__).parent
_CONFIG_DIR = _PKG_DIR / "configs"
_TEMPLATE_PATH = _PKG_DIR / "salome" / "templates" / "two_disk_geometry.py.j2"


def _load_domain_config() -> Dict[str, Any]:
    return json.loads((_CONFIG_DIR / "domain.json").read_text())


def _render_script(geometry: Dict[str, Any], mesh_cfg: Dict[str, Any], output_path: Path) -> str:
    template = Template(_TEMPLATE_PATH.read_text())
    return template.render(
        disk_radius=geometry["disk_radius"],
        disk_thickness=geometry["disk_thickness"],
        disk_gap=geometry["disk_gap"],
        inlet_hole_radius=geometry["inlet_hole_radius"],
        wall_gap=geometry["wall_gap"],
        max_element_size=geometry["max_element_size"],
        min_element_size=geometry["min_element_size"],
        fineness=int(mesh_cfg.get("fineness", 3)),
        output_path=str(output_path).replace("\\", "/"),
    )


def build_domain(
    geometry: Dict[str, Any],
    materials: Optional[Dict[str, Any]] = None,
    artifact_dir: str | Path = ".",
    *,
    initial_temperature_K: Optional[float] = None,
) -> str:
    _ = materials, initial_temperature_K  # sister-project contract; unused here.

    artifact_dir = Path(artifact_dir)
    artifact_dir.mkdir(parents=True, exist_ok=True)

    mesh_path = artifact_dir / "mesh.med"
    script_path = artifact_dir / "_salome_script.py"

    mesh_cfg = _load_domain_config().get("mesh", {})
    script_text = _render_script(geometry, mesh_cfg, mesh_path)
    script_path.write_text(script_text)

    run_salome_script(script_path, cwd=artifact_dir)

    if not mesh_path.exists():
        raise RuntimeError(f"SALOME ran to completion but did not produce {mesh_path}")

    return str(mesh_path.resolve())
