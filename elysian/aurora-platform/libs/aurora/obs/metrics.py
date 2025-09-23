# pyright: reportMissingImports=false
from __future__ import annotations

import math
import os
import time
from typing import Any, Dict, List, Optional, Tuple

METRICS_ENABLED = os.getenv("AURORA_METRICS_ENABLED", "1") not in ("0", "false", "False")

# Tentativa de Prometheus; se não houver, usamos store em memória
try:
    from prometheus_client import CONTENT_TYPE_LATEST, CollectorRegistry, generate_latest
    from prometheus_client import Counter as _PCounter  # type: ignore
    from prometheus_client import Histogram as _PHistogram

    _PROM = True
except Exception:
    _PROM = False
    CollectorRegistry = None  # type: ignore
    CONTENT_TYPE_LATEST = "text/plain; version=0.0.4"  # type: ignore

# ---------------------------
# Fallback simples: dicionários
# ---------------------------
_counters: Dict[str, Dict[Tuple[Tuple[str, str], ...], float]] = {}
_histograms_total: Dict[str, Dict[str, float]] = {}
_hist_stage: Dict[str, Dict[str, Dict[str, float]]] = {}

# NOVO: buffer de latências recentes (para percentis) — leve e offline
_LAT_RECENT_MAX = int(os.getenv("AURORA_LAT_RECENT_MAX", "256"))
_lat_recent: List[float] = []


def _counter_inc(name: str, labels: Optional[Dict[str, str]] = None, amount: float = 1.0) -> None:
    if not METRICS_ENABLED:
        return
    key = tuple(sorted((labels or {}).items()))
    _c = _counters.setdefault(name, {})
    _c[key] = _c.get(key, 0.0) + amount


def _hist_observe(name: str, value: float) -> None:
    if not METRICS_ENABLED:
        return
    h = _histograms_total.setdefault(name, {"count": 0.0, "sum": 0.0})
    h["count"] += 1.0
    h["sum"] += float(value)


def _hist_stage_observe(name: str, stage: str, value: float) -> None:
    if not METRICS_ENABLED:
        return
    hs = _hist_stage.setdefault(name, {})
    st = hs.setdefault(stage, {"count": 0.0, "sum": 0.0})
    st["count"] += 1.0
    st["sum"] += float(value)


def snapshot_json() -> Dict[str, Any]:
    counters_fmt: Dict[str, Dict[str, float]] = {}
    for metric, series in _counters.items():
        out_series: Dict[str, float] = {}
        for key, val in series.items():
            label_str = ",".join([f"{k}={v}" for k, v in key]) if key else "_"
            out_series[label_str] = val
        counters_fmt[metric] = out_series

    return {
        "counters": counters_fmt,
        "histograms": _histograms_total,
        "histograms_by_stage": _hist_stage,
        "latency_recent": {
            "count": len(_lat_recent),
            "p50": recent_percentile(0.50) if _lat_recent else None,
            "p95": recent_percentile(0.95) if _lat_recent else None,
        },
    }


# ---------------------------
# Prometheus (quando disponível)
# ---------------------------
if _PROM:
    _REG = CollectorRegistry()
    RAG_REQUESTS = _PCounter(
        "aurora_rag_requests_total",
        "Total de requisições ao endpoint /memory/ask",
        ["status"],
        registry=_REG,
    )
    RAG_DOCS = _PCounter(
        "aurora_rag_docs_considered_total",
        "Documentos considerados em busca de nível documento",
        registry=_REG,
    )
    RAG_CHUNKS = _PCounter(
        "aurora_rag_chunks_returned_total",
        "Chunks retornados ao usuário",
        registry=_REG,
    )
    RAG_LAT = _PHistogram(
        "aurora_rag_latency_seconds",
        "Latência total de /memory/ask em segundos",
        registry=_REG,
    )
    RAG_STAGE = _PHistogram(
        "aurora_rag_stage_seconds",
        "Latência por estágio do pipeline",
        labelnames=["stage"],
        registry=_REG,
    )


def inc_request(status: str) -> None:
    if not METRICS_ENABLED:
        return
    if _PROM:
        RAG_REQUESTS.labels(status=status).inc()  # type: ignore[name-defined]
    else:
        _counter_inc("aurora_rag_requests_total", {"status": status})


def inc_docs(n: int) -> None:
    if not METRICS_ENABLED:
        return
    if _PROM:
        RAG_DOCS.inc(n)  # type: ignore[name-defined]
    else:
        _counter_inc("aurora_rag_docs_considered_total", None, float(n))


def inc_chunks(n: int) -> None:
    if not METRICS_ENABLED:
        return
    if _PROM:
        RAG_CHUNKS.inc(n)  # type: ignore[name-defined]
    else:
        _counter_inc("aurora_rag_chunks_returned_total", None, float(n))


def observe_total(seconds: float) -> None:
    if not METRICS_ENABLED:
        return
    if _PROM:
        RAG_LAT.observe(seconds)  # type: ignore[name-defined]
    else:
        _hist_observe("aurora_rag_latency_seconds", seconds)
    # guarda em buffer recente
    _lat_recent.append(float(seconds))
    if len(_lat_recent) > _LAT_RECENT_MAX:
        del _lat_recent[: len(_lat_recent) - _LAT_RECENT_MAX]


def observe_stage(stage: str, seconds: float) -> None:
    if not METRICS_ENABLED:
        return
    if _PROM:
        RAG_STAGE.labels(stage=stage).observe(seconds)  # type: ignore[name-defined]
    else:
        _hist_stage_observe("aurora_rag_stage_seconds", stage, seconds)


class Timer:
    def __init__(self, stage: Optional[str] = None) -> None:
        self.stage = stage
        self.t0 = 0.0

    def __enter__(self):
        self.t0 = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc, tb):
        dt = time.perf_counter() - self.t0
        if self.stage:
            observe_stage(self.stage, dt)
        return False


def recent_percentile(p: float) -> Optional[float]:
    if not _lat_recent:
        return None
    arr = sorted(_lat_recent)
    if not arr:
        return None
    k = max(0, min(len(arr) - 1, int(math.ceil(p * len(arr)) - 1)))
    return float(arr[k])


# Exposto para a rota de /metrics
def prometheus_payload() -> Tuple[bytes, str]:
    if not _PROM:
        raise RuntimeError("Prometheus não disponível")
    data = generate_latest(_REG)  # type: ignore[name-defined]
    return data, CONTENT_TYPE_LATEST  # type: ignore[name-defined]
