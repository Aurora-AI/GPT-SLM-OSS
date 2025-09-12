import os
import sys

# Ensure the package sources are on sys.path so tests import the canonical aurora_platform
# when running pytest locally or in CI. This mirrors what CI should do (install/editable
# package or set PYTHONPATH), but is a minimal, low-risk shim for test discovery.
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC_PATH = os.path.join(PROJECT_ROOT, "aurora-core", "src")
if os.path.isdir(SRC_PATH) and SRC_PATH not in sys.path:
    sys.path.insert(0, SRC_PATH)

# Also add repository root scripts (some tests import from scripts/)
SCRIPTS_PATH = os.path.join(PROJECT_ROOT, "scripts")
if os.path.isdir(SCRIPTS_PATH) and SCRIPTS_PATH not in sys.path:
    sys.path.insert(0, SCRIPTS_PATH)
