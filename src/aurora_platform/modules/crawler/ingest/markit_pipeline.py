"""File ingestion pipeline built on top of mark-it-down."""

from __future__ import annotations

import hashlib
import os
import uuid
from typing import Any, Dict, List

from ..contracts import Asset, FileIngestResult
from ..util.mime import sniff_path
from ..util.obs import inc, timed

try:  # pragma: no cover - import guard
    from markitdown import MarkItDown  # type: ignore

    _MID_OK = True
except Exception:  # pragma: no cover - the dependency might be missing in some envs
    _MID_OK = False
    MarkItDown = None  # type: ignore


def _read_bytes(path: str) -> bytes:
    with open(path, "rb") as handle:
        return handle.read()


@timed("ingest.markit")
def convert_file_to_markdown(path: str) -> FileIngestResult:
    if not os.path.exists(path):
        raise FileNotFoundError(path)

    if not _MID_OK:
        raise RuntimeError("markitdown not available")

    trace_id = str(uuid.uuid4())
    mime = sniff_path(path)
    payload = _read_bytes(path)

    converter = MarkItDown()
    result = converter.convert(payload)

    text_md = getattr(result, "text_content", "") or ""

    assets: List[Asset] = []
    images = getattr(result, "images", None)
    if images:
        for item in images:
            content = getattr(item, "bytes", None)
            if not content:
                continue
            digest = hashlib.sha256(content).hexdigest()
            ext = (getattr(item, "ext", "") or "bin").lstrip(".")
            assets.append(
                Asset(
                    name=f"{digest}.{ext}",
                    sha256=digest,
                    mime=getattr(item, "mime_type", None),
                )
            )

    metadata: Dict[str, Any] = {
        "title": getattr(result, "title", None),
        "headings": [heading.text for heading in getattr(result, "headings", [])]
        if getattr(result, "headings", None)
        else [],
        "pages": getattr(result, "pages", None),
    }
    metadata["headings"] = [h.strip() for h in metadata["headings"] if isinstance(h, str)]

    inc("ingest.files")
    result_obj = FileIngestResult(
        schema_version="v1",
        trace_id=trace_id,
        source_path=path,
        mime=mime,
        text_md=text_md,
        assets=assets,
        metadata=metadata,
    )
    result_obj.assets = sorted(
        result_obj.assets,
        key=lambda asset: (asset.sha256, asset.name or ""),
    )
    return result_obj
