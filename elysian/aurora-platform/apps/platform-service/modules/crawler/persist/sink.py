"""Persistence utilities for crawler outputs (local CAS + optional S3)."""

from __future__ import annotations

import json
import os
import pathlib
from dataclasses import dataclass
from typing import Optional

from ..util.prom import C_SINK

CAS_DIR = pathlib.Path(os.getenv("CRAWLER_CAS_DIR", ".crawler_cas"))
S3_VERIFY_RATE = float(os.getenv("CRAWLER_S3_VERIFY_RATE", "0.05"))


@dataclass
class PersistOptions:
    s3_bucket: Optional[str] = None
    s3_prefix: str = "crawler"
    s3_region: Optional[str] = None


def _sha256(payload: bytes) -> str:
    import hashlib

    return hashlib.sha256(payload).hexdigest()


def _ensure_dirs(base: pathlib.Path) -> None:
    base.mkdir(parents=True, exist_ok=True)


def _write_if_missing(path: pathlib.Path, data: bytes) -> None:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


def persist_markdown(
    markdown: str,
    metadata: dict,
    *,
    options: Optional[PersistOptions] = None,
) -> str:
    """Persist Markdown + metadata to content-addressable storage."""

    payload = markdown.encode("utf-8")
    digest = _sha256(payload)
    bucket_dir = CAS_DIR / digest[:2] / digest[2:4]
    _ensure_dirs(bucket_dir)

    md_path = bucket_dir / f"{digest}.md"
    meta_path = bucket_dir / f"{digest}.json"

    try:
        _write_if_missing(md_path, payload)
        if not meta_path.exists():
            meta_path.write_text(
                json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        C_SINK.labels(dest="cas", result="ok").inc()
    except Exception:
        C_SINK.labels(dest="cas", result="error").inc()
        raise

    if options and options.s3_bucket:
        try:
            _upload_s3(md_path, meta_path, digest, options)
            if _should_verify():
                _verify_s3(md_path, digest, options)
            C_SINK.labels(dest="s3", result="ok").inc()
        except Exception:
            C_SINK.labels(dest="s3", result="error").inc()
            raise

    return digest


def _upload_s3(
    md_path: pathlib.Path, meta_path: pathlib.Path, digest: str, options: PersistOptions
) -> None:
    try:
        import boto3  # type: ignore
    except Exception:  # pragma: no cover - boto3 optional
        return

    client = boto3.client("s3", region_name=options.s3_region)
    prefix = options.s3_prefix.rstrip("/")
    for path in (md_path, meta_path):
        key = f"{prefix}/{digest}/{path.name}"
        content_type, _ = _guess_mime(path)
        extra = {"ContentType": content_type} if content_type else None
        upload_kwargs = {"Filename": str(path), "Bucket": options.s3_bucket, "Key": key}
        if extra:
            upload_kwargs["ExtraArgs"] = extra
        client.upload_file(**upload_kwargs)


def _should_verify() -> bool:
    import random

    return random.random() < S3_VERIFY_RATE


def _verify_s3(md_path: pathlib.Path, digest: str, options: PersistOptions) -> None:
    import boto3  # type: ignore

    client = boto3.client("s3", region_name=options.s3_region)
    prefix = options.s3_prefix.rstrip("/")
    key = f"{prefix}/{digest}/{md_path.name}"
    obj = client.get_object(Bucket=options.s3_bucket, Key=key)
    if obj.get("ContentLength") != md_path.stat().st_size:
        raise ValueError("S3 content-length mismatch")


def _guess_mime(path: pathlib.Path) -> tuple[str, Optional[str]]:
    import mimetypes

    mime, encoding = mimetypes.guess_type(str(path))
    return mime or "application/octet-stream", encoding
