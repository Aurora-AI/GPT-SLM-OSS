from __future__ import annotations

from fastapi import APIRouter, Response

from aurora.obs.metrics import prometheus_payload, snapshot_json

router = APIRouter(tags=["metrics"])


@router.get("/metrics")
def metrics_prometheus():
    # Tenta Prometheus; se indisponível, retorna snapshot JSON
    try:
        data, ctype = prometheus_payload()
        return Response(content=data, media_type=ctype)
    except Exception:
        return snapshot_json()


@router.get("/api/v1/metrics/snapshot")
def metrics_snapshot():
    return snapshot_json()
