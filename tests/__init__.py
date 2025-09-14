import os
import sys

# Ensure repository root and scripts directory are available early during pytest collection
_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

_SCRIPTS = os.path.join(_ROOT, 'scripts')
if os.path.isdir(_SCRIPTS) and _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)
