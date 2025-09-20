"""Standalone FastAPI application exposing crawler metrics."""

from __future__ import annotations

import os

from fastapi import FastAPI

from .util.prom import router as prom_router

try:  # pragma: no cover - sink optional in some deployments
    from .persist.sink import CAS_DIR
except Exception:  # pragma: no cover
    CAS_DIR = ".crawler_cas"

app = FastAPI(title="Aurora Crawler")


@app.get("/healthz")
def healthz() -> dict[str, object]:
    """Basic healthcheck endpoint with CAS visibility."""

    cas_ok = os.path.isdir(CAS_DIR)
    return {"ok": True, "cas": cas_ok, "cas_dir": str(CAS_DIR)}


app.include_router(prom_router)
