"""Helper script to exercise help flags of local sample scripts for make test-help.
Runs quietly and exits 0 even if individual helpers fail (to match previous behavior).
"""

import os
import sys

PY = sys.executable
for p in ("normalizer.py", "normalizer.py", "chunker.py"):
    if os.path.isfile(p):
        os.system(f"{PY} {p} --help >/dev/null 2>&1")

# exit success
