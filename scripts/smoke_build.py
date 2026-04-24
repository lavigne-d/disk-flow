"""End-to-end smoke check for the friction-turbine geometry builder.

Runs resolve_geometry on a hardcoded sample, then build_domain, and prints
the resulting mesh path. Intended to be invoked from the repo root:

    python scripts/smoke_build.py

Requires SALOME_BIN to be set to a salome / salome.bat executable path
(or `salome` to be on PATH).
"""
from __future__ import annotations

import sys
from pathlib import Path

# Make the repo root importable when this script is run directly.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fluid_machine.rotating.friction.constraints import resolve_geometry
from fluid_machine.rotating.friction.domain import build_domain


SAMPLE = {
    "disk_radius": 0.10,
    "disk_thickness": 0.003,
    "disk_gap": 0.002,
    "inlet_hole_radius": 0.015,
    "wall_gap": 0.010,
    "max_element_size": 0.003,
    "min_element_size": 0.0005,
}


def main() -> int:
    resolved = resolve_geometry(SAMPLE)
    print("Resolved geometry:")
    for k, v in resolved.items():
        print("  {:<25s} = {}".format(k, v))

    artifact_dir = Path(__file__).resolve().parents[1] / "out" / "smoke"
    mesh_path = build_domain(resolved, artifact_dir=artifact_dir)
    print("\nMesh written: {}".format(mesh_path))
    print("Size: {} bytes".format(Path(mesh_path).stat().st_size))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
