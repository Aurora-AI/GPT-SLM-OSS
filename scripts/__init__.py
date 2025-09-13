"""Compatibility shim for importing top-level scripts.* in tests."""

import sys
from pathlib import Path

# Ensure repository scripts directory is on sys.path (already root/scripts), but this ensures imports work
_here = Path(__file__).resolve().parent
if str(_here) not in sys.path:
    sys.path.insert(0, str(_here))
# optional scripts package
