#!/usr/bin/env python3
"""Benchmark helper for the Aurora crawler loaders.

Example usage:
    python scripts/crawler_benchmark.py --input ./tests/crawler/golden --output report.json
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from statistics import mean

# Ensure repository sources are importable without installing the package.
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "aurora-core" / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "aurora-core" / "src"))

from aurora_platform.ingest.docling_pipeline import extract_with_docling
from aurora_platform.modules.crawler.ingestion.docx_loader import load_docx


def _gather_files(root: Path) -> list[Path]:
    supported = {".docx", ".pdf"}
    return [path for path in root.rglob("*") if path.suffix.lower() in supported]


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    k = (len(ordered) - 1) * pct
    f = int(k)
    c = min(f + 1, len(ordered) - 1)
    if f == c:
        return ordered[f]
    return ordered[f] + (ordered[c] - ordered[f]) * (k - f)


def _run_docx(path: Path) -> dict[str, object]:
    blob = path.read_bytes()
    start = time.perf_counter()
    doc = load_docx(blob)
    dt = (time.perf_counter() - start) * 1000.0
    return {
        "path": str(path),
        "duration_ms": dt,
        "assets": len(doc.assets),
        "detected_mime": doc.metadata.get("detected_mime"),
    }


def _run_pdf(path: Path) -> dict[str, object]:
    blob = path.read_bytes()
    start = time.perf_counter()
    res = extract_with_docling(blob, emit_assets=True, emit_tables_csv=True)
    dt = (time.perf_counter() - start) * 1000.0
    return {
        "path": str(path),
        "duration_ms": dt,
        "tables": len(res.get("tables", [])),
        "assets": len(res.get("assets", [])),
        "detected_mime": res.get("metadata", {}).get("detected_mime"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark crawler load stages")
    parser.add_argument("--input", required=True, help="Directory containing docx/pdf samples")
    parser.add_argument("--output", required=True, help="Where to store the JSON report")
    args = parser.parse_args()

    corpus_root = Path(args.input).resolve()
    if not corpus_root.exists():
        raise SystemExit(f"Input directory not found: {corpus_root}")

    entries: list[dict[str, object]] = []
    docx_times: list[float] = []
    pdf_times: list[float] = []

    for path in _gather_files(corpus_root):
        if path.suffix.lower() == ".docx":
            record = _run_docx(path)
            docx_times.append(record["duration_ms"])  # type: ignore[arg-type]
        else:
            record = _run_pdf(path)
            pdf_times.append(record["duration_ms"])  # type: ignore[arg-type]
        entries.append(record)

    summary = {
        "count": len(entries),
        "docx": {
            "count": len(docx_times),
            "p95_ms": _percentile(docx_times, 0.95),
            "p99_ms": _percentile(docx_times, 0.99),
            "mean_ms": mean(docx_times) if docx_times else 0.0,
        },
        "pdf": {
            "count": len(pdf_times),
            "p95_ms": _percentile(pdf_times, 0.95),
            "p99_ms": _percentile(pdf_times, 0.99),
            "mean_ms": mean(pdf_times) if pdf_times else 0.0,
        },
        "entries": entries,
    }

    Path(args.output).write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
