"""Thin subprocess shim for invoking SALOME headlessly.

SALOME 9.x on Windows ships a top-level `run_salome.bat` that fires the
bundled Python with `START`, which detaches — breaking subprocess capture
and wait. The alternative the installer itself documents (a comment in
run_salome.bat) is to invoke the bundled Python directly on the `salome`
loader script. That's what we do.

Environment lookup (first one that resolves wins):
    SALOME_ROOT  — install directory (e.g. C:\\SALOME-9.15.0). Preferred;
                   we construct `<root>\\W64\\Python\\python3.exe <root>\\salome -t <script>`.
    SALOME_BIN   — direct-executable launcher that accepts `-t <script>`.
                   Escape hatch for non-standard layouts.
"""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import List, Optional


_ENV_ROOT = "SALOME_ROOT"
_ENV_BIN = "SALOME_BIN"


def resolve_salome_command(script_path: Path | str) -> List[str]:
    script_str = str(script_path)

    root_env = os.environ.get(_ENV_ROOT)
    if root_env:
        root = Path(root_env)
        py = root / "W64" / "Python" / "python3.exe"
        salome_script = root / "salome"
        if not py.exists():
            raise RuntimeError(f"{_ENV_ROOT}={root}: expected bundled python at {py}")
        if not salome_script.exists():
            raise RuntimeError(f"{_ENV_ROOT}={root}: expected loader script at {salome_script}")
        return [str(py), str(salome_script), "-t", script_str]

    bin_env = os.environ.get(_ENV_BIN)
    if bin_env:
        return [bin_env, "-t", script_str]

    found = shutil.which("salome")
    if found:
        return [found, "-t", script_str]

    raise RuntimeError(
        f"SALOME not found. Set {_ENV_ROOT} to the install root "
        "(e.g. C:\\SALOME-9.15.0), or set "
        f"{_ENV_BIN} to a direct-executable launcher that accepts `-t <script>`, "
        "or put salome on PATH."
    )


def run_salome_script(
    script_path: Path | str,
    *,
    cwd: Optional[Path | str] = None,
    timeout: float = 600.0,
) -> subprocess.CompletedProcess:
    cmd = resolve_salome_command(script_path)
    result = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        timeout=timeout,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(
            "SALOME script failed (exit {code}).\n"
            "CMD: {cmd}\n"
            "--- STDOUT ---\n{out}\n"
            "--- STDERR ---\n{err}".format(
                code=result.returncode,
                cmd=" ".join(cmd),
                out=result.stdout,
                err=result.stderr,
            )
        )
    return result
