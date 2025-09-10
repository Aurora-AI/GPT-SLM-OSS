from __future__ import annotations

import os
import uuid

from fastapi import APIRouter

from aurora.memory.models import AskRequest, IngestedDocument
from aurora.memory.rag_pipeline import ask, index_document
from aurora.obs.metrics import snapshot_json

router = APIRouter(tags=["health"])

# Defaults SLO (ajustáveis por env)
SLO_P50 = float(os.getenv("AURORA_SLO_P50", "0.8"))
SLO_P95 = float(os.getenv("AURORA_SLO_P95", "2.5"))


@router.get("/api/v1/memory/health")
def memory_health():
    # 1) probe opcional (deixa cacheado pelo index_document; barato no fallback)
    probe_id = f"health-{uuid.uuid4().hex[:8]}"
    index_document(
        IngestedDocument(
            doc_id=probe_id,
            title="Probe Saúde",
            text="Documento de saúde da Memória Ativa para verificação E2E.",
            url=None,
            metadata={"source": "healthcheck"},
        )
    )
    _ = ask(AskRequest(query="saúde da memória ativa", k=1))

    # 2) métricas recentes
    snap = snapshot_json()
    lat = snap.get("latency_recent") or {}
    p50 = float(lat.get("p50") or 0.0)
    p95 = float(lat.get("p95") or 0.0)
    status = "green" if (p50 <= SLO_P50 and p95 <= SLO_P95) else "yellow"

    return {
        "status": status,
        "slo": {"p50_target": SLO_P50, "p95_target": SLO_P95},
        "latency_recent": {"p50": p50, "p95": p95, "count": lat.get("count", 0)},
        "notes": "Status calculado a partir de amostras recentes (buffer local).",
    }
