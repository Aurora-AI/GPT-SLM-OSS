"""Compatibility package for legacy imports referencing `aurora_core`.

This package exposes a synthetic subpackage `aurora_core.src` whose
__path__ points to the on-disk `aurora_core/src` directory. This makes
imports like `aurora_core.src.aurora_platform.services` resolve to the
files under `aurora_core/src/aurora_platform` without requiring tests to
rewrite import statements.

This is a transitional shim; remove it when the codebase no longer uses
the legacy `aurora_core.src.*` import paths.
"""

import os
import sys
from types import ModuleType

# Ensure the package's on-disk 'src' directory is available as a proper
# subpackage for importlib. This mirrors how a package with a nested
# directory structure would behave.
_pkg_dir = os.path.dirname(__file__)
_src_dir = os.path.join(_pkg_dir, "src")

_src_mod_name = "aurora_core.src"
if _src_mod_name not in sys.modules:
    src_mod = ModuleType(_src_mod_name)
    # Make importlib treat it as a package by providing __path__ pointing
    # to the on-disk directory where subpackages live.
    src_mod.__path__ = [_src_dir]
    sys.modules[_src_mod_name] = src_mod
