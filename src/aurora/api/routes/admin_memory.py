from __future__ import annotations

import os

from fastapi import APIRouter, HTTPException

from aurora.memory.ops import backfill_from_dir, restore_from_jsonl, retention_sweep, snapshot_to_jsonl

router = APIRouter(tags=["memory-admin"])


def _guard() -> None:
    if os.getenv("AURORA_SNAPSHOT_ENABLE", "0") not in ("1", "true", "True"):
        raise HTTPException(status_code=403, detail="Snapshots/restore desabilitados")


@router.post("/api/v1/memory/admin/snapshot")
def api_snapshot(out_path: str = "/tmp/aurora_snapshot.jsonl"):
    _guard()
    return snapshot_to_jsonl(out_path)


@router.post("/api/v1/memory/admin/restore")
def api_restore(in_path: str = "/tmp/aurora_snapshot.jsonl"):
    _guard()
    return restore_from_jsonl(in_path)


@router.post("/api/v1/memory/admin/backfill")
def api_backfill(path: str, ext: str = "*.txt"):
    _guard()
    return backfill_from_dir(path, ext=ext)


@router.post("/api/v1/memory/admin/retention")
def api_retention(ttl_seconds: int = 30 * 24 * 3600):
    _guard()
    return retention_sweep(ttl_seconds=ttl_seconds)
