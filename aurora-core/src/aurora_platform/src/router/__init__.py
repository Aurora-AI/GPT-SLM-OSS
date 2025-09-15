# Compatibility shim: allow imports like `aurora_platform.src.router` to resolve
# by importing the implementation from the `src.router` package (aurora-platform/src/router).

"""Shim so `aurora_platform.src.router` forwards to the real `src.router` package.

This ensures both import styles work in CI where src roots are arranged.

The shim imports `src.router` and then ensures that
`aurora_platform.src.router` and any child modules (e.g. `aurora_platform.src.router.router_service`)
are available in sys.modules and attribute-access delegates to the real implementation.
"""

import importlib
import importlib.util
import os
import sys
import types

IMPLEMENTATION = "src.router"


def _make_proxy_module(target_mod, proxy_name):
    # create a lightweight module that exposes attributes from the real module
    mod = types.ModuleType(proxy_name)
    mod.__dict__.update({k: getattr(target_mod, k) for k in dir(target_mod) if not k.startswith("__")})
    # keep a reference to the real module for any callers that need it
    mod.__dict__["_implementation_module"] = target_mod
    return mod


try:
    impl = importlib.import_module(IMPLEMENTATION)
    # create the package module for aurora_platform.src.router
    proxy_name = __name__
    proxy_mod = _make_proxy_module(impl, proxy_name)
    # if the implementation is a package, make the proxy a package too so
    # import machinery can find submodules (e.g. router_service)
    if hasattr(impl, "__path__"):
        proxy_mod.__path__ = list(getattr(impl, "__path__"))
    proxy_mod.__package__ = proxy_name
    # register the proxy and also map submodules (child modules) to the real ones
    sys.modules[proxy_name] = proxy_mod

    # for any already-importable submodules under src.router, ensure dotted names exist
    for name, module in list(sys.modules.items()):
        if name.startswith(IMPLEMENTATION + "."):
            # map src.router.sub -> aurora_platform.src.router.sub
            suffix = name[len(IMPLEMENTATION) :]  # e.g. '.router_service'
            alias = proxy_name + suffix
            sys.modules[alias] = module
            # also set attribute on the proxy package for direct access
            try:
                attr = suffix.lstrip(".")
                setattr(proxy_mod, attr, module)
            except Exception:
                pass

    # also attempt to import common known children and map them if present
    for child in getattr(impl, "__all__", []) + ["router_service", "handlers"]:
        child_name = f"{IMPLEMENTATION}.{child}"
        try:
            child_mod = importlib.import_module(child_name)
            sys.modules[f"{proxy_name}.{child}"] = child_mod
            try:
                setattr(proxy_mod, child, child_mod)
            except Exception:
                pass
        except Exception:
            # ignore missing optional children
            pass
    # Explicitly ensure the common router_service module is addressable from the
    # legacy path `aurora_platform.src.router.router_service` by mapping it in
    # sys.modules to the real implementation if available.
    try:
        real_rs = importlib.import_module(f"{IMPLEMENTATION}.router_service")
        sys.modules[f"{proxy_name}.router_service"] = real_rs
        try:
            setattr(proxy_mod, "router_service", real_rs)
        except Exception:
            pass
    except Exception:
        # Try to load the implementation file directly from the aurora-platform tree
        try:
            repo_root = os.getcwd()
            candidate = os.path.join(repo_root, "aurora-platform", "src", "router", "router_service.py")
            if os.path.isfile(candidate):
                spec = importlib.util.spec_from_file_location(f"{proxy_name}.router_service", candidate)
                if spec and spec.loader:
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)
                    sys.modules[f"{proxy_name}.router_service"] = module
                    sys.modules[f"src.router.router_service"] = module
                    try:
                        setattr(proxy_mod, "router_service", module)
                    except Exception:
                        pass
        except Exception:
            pass
except Exception:
    # If the straightforward import failed, try a stronger fallback: load the
    # implementation directly from the aurora-platform source tree so that
    # `aurora_platform.src.router` (and its `router_service`) are available
    # during pytest collection in CI. This covers cases where PYTHONPATH isn't
    # configured the same way in CI as local dev.
    try:
        repo_root = os.getcwd()
        candidate_pkg = os.path.join(repo_root, "aurora-platform", "src", "router")
        impl = None
        if os.path.isdir(candidate_pkg):
            init_file = os.path.join(candidate_pkg, "__init__.py")
            if os.path.isfile(init_file):
                spec = importlib.util.spec_from_file_location(IMPLEMENTATION, init_file)
                if spec and spec.loader:
                    impl = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(impl)
                    # register submodules found in the package directory so
                    # imports like src.router.router_service resolve
                    for root, _, files in os.walk(candidate_pkg):
                        for f in files:
                            if f.endswith(".py") and f != "__init__.py":
                                rel = os.path.relpath(os.path.join(root, f), candidate_pkg)
                                mod_name = rel.replace(os.sep, ".")[:-3]
                                full_mod = f"{IMPLEMENTATION}.{mod_name}"
                                try:
                                    file_path = os.path.join(root, f)
                                    spec2 = importlib.util.spec_from_file_location(full_mod, file_path)
                                    if spec2 and spec2.loader:
                                        m = importlib.util.module_from_spec(spec2)
                                        spec2.loader.exec_module(m)
                                        sys.modules[full_mod] = m
                                except Exception:
                                    pass
        if impl is None:
            # leave minimal placeholder to avoid import-time crashes during discovery
            __all__ = []
        else:
            # create the proxy module now that impl is available
            proxy_name = __name__
            proxy_mod = _make_proxy_module(impl, proxy_name)
            if hasattr(impl, "__path__"):
                proxy_mod.__path__ = list(getattr(impl, "__path__"))
            proxy_mod.__package__ = proxy_name
            sys.modules[proxy_name] = proxy_mod
            # map known children
            for name, module in list(sys.modules.items()):
                if name.startswith(IMPLEMENTATION + "."):
                    suffix = name[len(IMPLEMENTATION) :]
                    alias = proxy_name + suffix
                    sys.modules[alias] = module
                    try:
                        attr = suffix.lstrip(".")
                        setattr(proxy_mod, attr, module)
                    except Exception:
                        pass
            try:
                real_rs = importlib.import_module(f"{IMPLEMENTATION}.router_service")
                sys.modules[f"{proxy_name}.router_service"] = real_rs
                try:
                    setattr(proxy_mod, "router_service", real_rs)
                except Exception:
                    pass
            except Exception:
                # attempt direct file load for router_service
                try:
                    candidate = os.path.join(repo_root, "aurora-platform", "src", "router", "router_service.py")
                    if os.path.isfile(candidate):
                        spec = importlib.util.spec_from_file_location(f"{proxy_name}.router_service", candidate)
                        if spec and spec.loader:
                            module = importlib.util.module_from_spec(spec)
                            spec.loader.exec_module(module)
                            sys.modules[f"{proxy_name}.router_service"] = module
                            sys.modules[f"{IMPLEMENTATION}.router_service"] = module
                            try:
                                setattr(proxy_mod, "router_service", module)
                            except Exception:
                                pass
                except Exception:
                    pass
    except Exception:
        __all__ = []
