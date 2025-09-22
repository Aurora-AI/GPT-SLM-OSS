import importlib

import pytest


@pytest.mark.xfail(reason="Missing module: aurora_platform.modules.crawler.app")
def test_healthz_import_and_route_presence():
    """Smoke test ensuring crawler FastAPI app exposes /healthz."""

    module = importlib.import_module("aurora_platform.modules.crawler.app")
    app = getattr(module, "app", None)
    assert app is not None, "FastAPI app not found"

    paths = {getattr(route, "path", None)
             for route in getattr(app, "routes", [])}
    assert "/healthz" in paths, "Expected /healthz route not found"

    if "/metrics" not in paths:
        print(
            "[warn] /metrics route not mounted; ensure Prometheus router inclusion if required")
