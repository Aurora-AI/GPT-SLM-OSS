"""
Compatibility shim: expose the canonical 'aurora_platform' package under
the legacy import path 'aurora_core.src.aurora_platform' or 'aurora_core.src'.

This file makes 'from aurora_core.src.aurora_platform import X' resolve to
the actual package located in 'aurora-core/src/aurora_platform'.
"""
import importlib
import os
import sys

# Determine canonical package path
_repo_root = os.path.abspath(os.path.join(
    os.path.dirname(__file__), '..', '..', '..'))
_canonical_src = os.path.join(_repo_root, 'aurora-core', 'src')
if os.path.isdir(_canonical_src) and _canonical_src not in sys.path:
    sys.path.insert(0, _canonical_src)

# Re-export the canonical aurora_platform package
_canonical = importlib.import_module('aurora_platform')
for _name, _obj in vars(_canonical).items():
    if _name.startswith('__'):
        continue
    globals()[_name] = _obj

# Ensure importlib can resolve submodules under the legacy dotted path by
# inserting module aliases into sys.modules pointing to the canonical
# modules. This makes statements like
#   from aurora_core.src.aurora_platform.services import X
# succeed because importlib will find the module object.
_alias_pkg = 'aurora_core.src.aurora_platform'
if _alias_pkg not in sys.modules:
    sys.modules[_alias_pkg] = _canonical

# If the canonical package has subpackages (like 'services'), alias them
for _attr in ('services', 'modules', 'core', 'clients', 'api'):
    try:
        _sub = importlib.import_module(f"aurora_platform.{_attr}")
    except Exception:
        _sub = None
    if _sub is not None:
        alias_name = f"{_alias_pkg}.{_attr}"
        if alias_name not in sys.modules:
            sys.modules[alias_name] = _sub
    else:
        # As a fallback, if the canonical subpackage exists on-disk under
        # aurora_core/src/aurora_platform/<sub>, create a ModuleType with
        # __path__ pointing to that directory so dotted imports succeed.
        try:
            # Check for subpackage under the local aurora_core/src tree
            local_pkg_dir = os.path.join(os.path.dirname(__file__), _attr)
            # Also check canonical package location under aurora-core/src
            canonical_pkg_dir = os.path.join(
                _canonical_src, 'aurora_platform', _attr)
            chosen = None
            if os.path.isdir(local_pkg_dir):
                chosen = local_pkg_dir
            elif os.path.isdir(canonical_pkg_dir):
                chosen = canonical_pkg_dir
            if chosen:
                from types import ModuleType as _MT

                alias_sub = f"{_alias_pkg}.{_attr}"
                if alias_sub not in sys.modules:
                    m = _MT(alias_sub)
                    m.__path__ = [chosen]
                    sys.modules[alias_sub] = m
        except Exception:
            pass
