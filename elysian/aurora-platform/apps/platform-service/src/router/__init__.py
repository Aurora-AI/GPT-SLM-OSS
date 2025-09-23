from __future__ import annotations

import importlib
import sys


# lazy attribute access: só importa o módulo pesado quando solicitado
def __getattr__(name: str):
    if name == "router_service":
        mod = importlib.import_module("router.router_service")
        # cacheia no namespace do pacote e em sys.modules
        sys.modules[__name__ + ".router_service"] = mod
        globals()["router_service"] = mod
        return mod
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__():
    # expõe o submódulo para ferramentas de introspecção
    return sorted(list(globals().keys()) + ["router_service"])
