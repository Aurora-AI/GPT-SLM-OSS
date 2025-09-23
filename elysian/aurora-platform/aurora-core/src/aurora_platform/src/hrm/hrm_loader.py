"""
Compatibility shim for hrm_loader: loads the original module file from
aurora-platform/src/hrm/hrm_loader.py and re-exports its public symbols.
"""

import importlib.util
from pathlib import Path

_real = (
    Path(__file__).resolve().parents[5].parent / "aurora-platform" / "src" / "hrm" / "hrm_loader.py"
)
if _real.exists():
    spec = importlib.util.spec_from_file_location("aurora_platform.src.hrm.hrm_loader", str(_real))
    if spec and spec.loader:
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for k in dir(mod):
            if not k.startswith("__"):
                globals()[k] = getattr(mod, k)
