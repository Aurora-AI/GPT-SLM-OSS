from __future__ import annotations

import json
import os
from dataclasses import asdict
from time import perf_counter
from typing import Any, Dict, Iterable, List, Mapping

from aurora_platform.modules.crawler.chunking import policies as chunk_policies
from aurora_platform.modules.crawler.chunking.splitter import split_markdown
from aurora_platform.modules.crawler.contracts import (
    ChunkRecord,
    IngestionRecord,
    LoaderRequest,
    PipelineDebug,
    PipelineStage,
)
from aurora_platform.modules.crawler.ingestion.dedupe import compute_id
from aurora_platform.modules.crawler.ingestion.metadata import CanonicalMetadata
from aurora_platform.modules.crawler.ingestion.normalizer import to_markdown
from aurora_platform.modules.crawler.util.observability import COUNTERS, METRICS, inc
from aurora_platform.modules.crawler.util.otel import start_span


def _resolve_feature_flags(
    media_type: str, overrides: Mapping[str, Any] | None = None
) -> Dict[str, Any]:
    flags: Dict[str, Any] = {
        "pipeline_version": os.getenv("AURORA_CRAWLER_PIPELINE_VERSION", "v2"),
        "legacy_media_types": {
            mt.strip().lower()
            for mt in os.getenv("AURORA_CRAWLER_PIPELINE_LEGACY_MEDIA", "").split(",")
            if mt.strip()
        },
    }
    env_force = os.getenv(f"AURORA_CRAWLER_FORCE_LEGACY_{media_type.upper()}")
    if env_force is not None:
        flags["force_legacy"] = env_force.lower() not in {"0", "false", "off"}
    if overrides:
        flags.update(dict(overrides))
    return flags


def _should_use_legacy(media_type: str, flags: Mapping[str, Any]) -> bool:
    if flags.get("force_legacy"):
        return True
    legacy_media = flags.get("legacy_media_types")
    if isinstance(legacy_media, Iterable):
        return media_type.lower() in {str(item).lower() for item in legacy_media}
    return False


def _build_record(request: LoaderRequest, flags: Dict[str, Any]) -> IngestionRecord:
    debug = PipelineDebug(feature_flags=dict(flags))

    # Loader stage is effectively a pass-through for Week 1
    debug.stage_timings_ms[PipelineStage.LOADER.value] = 0.0
    inc("pipeline.loader")

    # Normalizer stage
    with start_span("crawler.normalizer", {"media_type": request.media_type}):
        norm_start = perf_counter()
        meta = CanonicalMetadata(
            source=request.source,
            tags=dict(request.tags),
            raw={"media_type": request.media_type},
        )
        normalized = to_markdown(request.content or "", meta)
        debug.stage_timings_ms[PipelineStage.NORMALIZER.value] = (
            perf_counter() - norm_start
        ) * 1000.0
    inc("pipeline.normalizer")

    # Metadata enricher stage (adds policy + basic fields)
    with start_span("crawler.metadata", {"media_type": request.media_type}):
        meta_start = perf_counter()
        enriched_meta = asdict(normalized.meta)
        enriched_meta.setdefault("raw", {})

        policy = chunk_policies.for_source(request.media_type)
        enriched_meta["raw"].setdefault("chunk_policy", policy)
        debug.stage_timings_ms[PipelineStage.METADATA.value] = (
            perf_counter() - meta_start
        ) * 1000.0
    inc("pipeline.metadata")

    # Deduper stage (compute canonical id)
    with start_span("crawler.deduper"):
        dedupe_start = perf_counter()
        document_id = compute_id(normalized)
        debug.stage_timings_ms[PipelineStage.DEDUPER.value] = (
            perf_counter() - dedupe_start
        ) * 1000.0
    inc("pipeline.deduper")

    # Chunker stage
    with start_span(
        "crawler.chunker",
        {"policy_size": policy.get("size"), "policy_overlap": policy.get("overlap")},
    ):
        chunk_start = perf_counter()
        chunks_raw = split_markdown(
            normalized.markdown,
            chunk_size=int(policy.get("size", 800)),
            overlap=int(policy.get("overlap", 100)),
        )
        chunks: List[ChunkRecord] = []
        for index, payload in enumerate(chunks_raw):
            text = payload.get("text", "") if isinstance(payload, dict) else str(payload)
            chunk = ChunkRecord(
                id=f"{document_id}::{index}",
                text=text,
                source=request.media_type,
                order=index,
                metadata={
                    "chunk_size": policy.get("size"),
                    "chunk_overlap": policy.get("overlap"),
                },
            )
            chunks.append(chunk)
        debug.stage_timings_ms[PipelineStage.CHUNKER.value] = (
            perf_counter() - chunk_start
        ) * 1000.0
    inc("pipeline.chunker", len(chunks))

    # Sink stage is managed by callers (save_record); keep a placeholder timing
    debug.stage_timings_ms[PipelineStage.SINK.value] = 0.0
    inc("pipeline.sink")

    record = IngestionRecord(
        document_id=document_id,
        source=request.source,
        media_type=request.media_type,
        markdown=normalized.markdown,
        metadata=enriched_meta,
        chunks=chunks,
        tags=dict(request.tags),
        debug=debug,
    )
    return record


def _run_ingestion_modern(request: LoaderRequest, flags: Dict[str, Any]) -> IngestionRecord:
    record = _build_record(request, flags)
    record.debug.feature_flags.setdefault("mode", "modern")
    return record


def _run_ingestion_legacy(request: LoaderRequest, flags: Dict[str, Any]) -> IngestionRecord:
    # Legacy path keeps the same implementation for Week 1 but flags the mode.
    record = _build_record(request, flags)
    record.debug.feature_flags.setdefault("mode", "legacy")
    return record


def run_ingestion(
    *,
    content: str,
    media_type: str,
    source: str,
    tags: Dict[str, Any] | None = None,
    feature_flags: Mapping[str, Any] | None = None,
) -> Dict[str, Any]:
    request = LoaderRequest(source=source, media_type=media_type, content=content, tags=tags or {})
    flags = _resolve_feature_flags(media_type, feature_flags)
    with start_span("crawler.pipeline", {"media_type": media_type}):
        if _should_use_legacy(media_type, flags):
            record = _run_ingestion_legacy(request, flags)
        else:
            record = _run_ingestion_modern(request, flags)
    payload = record.model_dump(by_alias=True)
    payload.setdefault("schema_version", record.schema_version)
    payload.setdefault("trace_id", record.trace_id)
    payload["_metrics"] = {
        "timers": {
            key: (sum(values) / len(values)) if values else 0.0 for key, values in METRICS.items()
        },
        "counters": dict(COUNTERS),
    }
    return payload


def save_record(
    record: IngestionRecord | Dict[str, Any], out_dir: str = "artifacts/ingested"
) -> str:
    os.makedirs(out_dir, exist_ok=True)
    payload: Dict[str, Any]
    if isinstance(record, IngestionRecord):
        payload = record.model_dump(by_alias=True)
    else:
        payload = dict(record)
    path = os.path.join(out_dir, f"{payload['id']}.jsonl")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(payload, ensure_ascii=False) + "\n")
    return path


__all__ = ["run_ingestion", "save_record"]
