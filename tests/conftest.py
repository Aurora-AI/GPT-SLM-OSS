import os
import sys
import tempfile
from pathlib import Path

# Ensure the package sources are on sys.path so tests import the canonical aurora_platform
# when running pytest locally or in CI. This mirrors what CI should do (install/editable
# package or set PYTHONPATH), but is a minimal, low-risk shim for test discovery.
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
# Also ensure repository root is on sys.path so packages at repo top-level (like aurora_core)
# are importable during tests.
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
SRC_PATH = os.path.join(PROJECT_ROOT, "aurora-core", "src")
if os.path.isdir(SRC_PATH) and SRC_PATH not in sys.path:
    sys.path.insert(0, SRC_PATH)

# Also add repository-level 'src' so imports like `aurora.api` resolve during tests
REPO_SRC = os.path.join(PROJECT_ROOT, "src")
if os.path.isdir(REPO_SRC) and REPO_SRC not in sys.path:
    sys.path.insert(0, REPO_SRC)

# Also add repository root scripts (some tests import from scripts/)
SCRIPTS_PATH = os.path.join(PROJECT_ROOT, "scripts")
if os.path.isdir(SCRIPTS_PATH) and SCRIPTS_PATH not in sys.path:
    sys.path.insert(0, SCRIPTS_PATH)

# Ensure tests run with TESTING=1
os.environ.setdefault("TESTING", "1")

# Use a repository-local temp dir to avoid cross-device rename issues
REPO_TMP = os.path.join(PROJECT_ROOT, ".tmp")
os.makedirs(REPO_TMP, exist_ok=True)
tempfile.tempdir = REPO_TMP
os.environ.setdefault("TMPDIR", REPO_TMP)

# Make sure the repo root is the cwd for file-based tests
try:
    Path(PROJECT_ROOT)
    # do not change cwd unconditionally; tests assume repo root
except Exception:
    pass
