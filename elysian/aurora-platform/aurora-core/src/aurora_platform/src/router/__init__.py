"""
Shim/proxy para garantir a compatibilidade de importação com a estrutura legada
que pode tentar importar 'aurora_platform.src.router'.
"""

import importlib
import sys
import types

# ModuleType-based lazy module so Python's import machinery (and `from .. import`)
# semantics work as expected. The real implementation (router.router_service)
# is only imported when attributes are accessed.


class _LazyRouterModule(types.ModuleType):
    def __init__(self, name: str):
        super().__init__(name)
        self._loaded = False
        self._mod = None

    def _load(self):
        if self._loaded:
            return
        self._loaded = True
        try:
            # Ensure top-level 'router' package and its submodule are importable
            importlib.import_module('router')
            importlib.import_module('router.router_service')
            self._mod = sys.modules.get(
                'router') or sys.modules.get('router.router_service')
        except Exception:
            raise

    def __getattr__(self, item):
        # Delegate attribute access to the real module after loading
        self._load()
        if self._mod is None:
            raise ImportError('router implementation could not be loaded')
        return getattr(self._mod, item)


# Create module instances for the package and submodule names so importlib
# returns a proper module object which proxies to the real implementation.
pkg_name = __name__
submod_name = pkg_name + ".router_service"
if pkg_name not in sys.modules:
    pkg_mod = _LazyRouterModule(pkg_name)
    # mark as package
    pkg_mod.__path__ = []
    sys.modules[pkg_name] = pkg_mod
else:
    pkg_mod = sys.modules[pkg_name]
    # If the legacy top-level 'router' package exists on sys.path, map it to the
    # legacy import path so importlib can find router.router_service under the
    # aurora package structure.
    if 'router' in sys.modules:
        sys.modules[pkg_name] = sys.modules['router']
        pkg_mod = sys.modules[pkg_name]
# Do NOT pre-populate sys.modules[submod_name]. Allow importlib to locate
# and load the real submodule (router.router_service) from the legacy
# implementation path. The package-level lazy module will handle attribute
# access for `aurora_platform.src.router.router_service` (e.g. via
# `aurora_platform.src.router.router_service` attribute access), while
# importlib will be free to import the real module when requested.
