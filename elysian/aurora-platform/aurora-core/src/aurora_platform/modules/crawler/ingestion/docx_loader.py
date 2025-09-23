"""DOCX loader that prefers MarkItDown and falls back to python-docx."""

from __future__ import annotations

import io
import mimetypes
from typing import Any, Dict, List
from zipfile import ZipFile
import xml.etree.ElementTree as ET

from aurora_platform.modules.crawler.contracts import Asset, LoadedDocument
from aurora_platform.modules.crawler.util.assets import save_asset, sha256_digest
from aurora_platform.modules.crawler.util.observability import inc, timed
from .guards import assert_safe_blob

try:  # Optional dependency for high-fidelity conversion
    from markitdown import MarkItDown  # type: ignore

    _MARKITDOWN_AVAILABLE = True
except Exception:  # pragma: no cover - markitdown may be absent locally
    MarkItDown = None  # type: ignore
_MARKITDOWN_AVAILABLE = False

try:  # Fallback dependency
    from docx import Document as DocxDocument  # type: ignore

    _DOCX_AVAILABLE = True
except Exception:  # pragma: no cover
    DocxDocument = None  # type: ignore
_DOCX_AVAILABLE = False

_DOCX_ALLOWED_MIMES = {
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/zip",
}


def _normalise_markdown(md: str) -> str:
    lines = [line.rstrip() for line in md.replace("\r\n", "\n").split("\n")]
    # collapse multiple trailing blank lines but keep intentional spacing
    normalised: List[str] = []
    blank = False
    for line in lines:
        if line.strip():
            normalised.append(line)
            blank = False
        else:
            if not blank:
                normalised.append("")
            blank = True
    return "\n".join(normalised).strip()


def _collect_docx_images(document: "DocxDocument") -> List[Asset]:  # type: ignore
    assets: List[Asset] = []
    if not document:
        return assets
    rels = getattr(document.part, "rels", {})
    for rel in rels.values():
        target = getattr(rel, "_target", None) or getattr(rel, "target_part", None)
        if target is None:
            continue
        reltype = getattr(rel, "reltype", "")
        if "image" not in str(reltype).lower():
            continue
        content = getattr(target, "blob", None)
        if not content:
            continue
        name, path = save_asset(content, mime=getattr(target, "content_type", None))
        assets.append(Asset(name=name, path=path, sha256=sha256_digest(content)))
        inc("loader.docx.assets")
    return assets


def _convert_with_markitdown(blob: bytes) -> LoadedDocument:
    if not _MARKITDOWN_AVAILABLE:
        raise RuntimeError("markitdown not installed")
    assert MarkItDown is not None  # appease type checkers

    converter = MarkItDown()
    try:
        result = converter.convert(blob)
    except TypeError:
        # Some versions expect a file-like object
        result = converter.convert(io.BytesIO(blob))  # type: ignore[arg-type]

    text_md = _normalise_markdown(getattr(result, "text_content", "") or "")
    metadata: Dict[str, Any] = {
        "title": getattr(result, "title", None),
        "headings": [
            getattr(h, "text", "").strip()
            for h in getattr(result, "headings", [])
            if getattr(h, "text", None)
        ],
    }

    assets: List[Asset] = []
    for image in getattr(result, "images", []) or []:
        payload = getattr(image, "bytes", None)
        if not payload:
            continue
        name, path = save_asset(payload, mime=getattr(image, "mime_type", None))
        assets.append(Asset(name=name, path=path, sha256=sha256_digest(payload)))
        inc("loader.docx.assets")

    assets = sorted(assets, key=lambda a: a.sha256)
    return LoadedDocument(schema_version="v1", text_md=text_md, assets=assets, metadata=metadata)


def _convert_with_docx(blob: bytes) -> LoadedDocument:
    if not _DOCX_AVAILABLE:
        return _convert_with_zip(blob)
    assert DocxDocument is not None

    document = DocxDocument(io.BytesIO(blob))
    blocks: List[str] = []
    headings: List[str] = []
    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if not text:
            continue
        style_name = (getattr(paragraph.style, "name", "") or "").lower()
        if "heading" in style_name:
            prefix = "#" * min(
                6, int(style_name.split()[-1]) if style_name.split()[-1].isdigit() else 1
            )
            blocks.append(f"{prefix} {text}")
            headings.append(text)
        elif "bullet" in style_name:
            blocks.append(f"- {text}")
        elif "number" in style_name:
            blocks.append(f"1. {text}")
        else:
            blocks.append(text)

    # Tables
    for table in document.tables:
        rows = []
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            if any(cell for cell in cells):
                rows.append(cells)
        if not rows:
            continue
        header = rows[0]
        table_lines = [
            "| " + " | ".join(header) + " |",
            "| " + " | ".join(["---"] * len(header)) + " |",
        ]
        for body_row in rows[1:]:
            table_lines.append("| " + " | ".join(body_row) + " |")
        blocks.append("\n".join(table_lines))
    markdown = _normalise_markdown("\n\n".join(blocks))

    metadata: Dict[str, Any] = {
        "title": getattr(document.core_properties, "title", None) or None,
        "headings": headings,
    }
    assets = sorted(_collect_docx_images(document), key=lambda a: a.sha256)
    assets = sorted(assets, key=lambda a: a.sha256)
    return LoadedDocument(schema_version="v1", text_md=markdown, assets=assets, metadata=metadata)


@timed("loader.docx")
def load_docx(blob: bytes, *, emit_assets: bool = True) -> LoadedDocument:
    """Convert a DOCX blob into a ``LoadedDocument`` representation."""

    detected = assert_safe_blob(blob, _DOCX_ALLOWED_MIMES)
    try:
        document = _convert_with_markitdown(blob)
    except Exception:
        document = _convert_with_docx(blob)

    if not emit_assets and document.assets:
        document = LoadedDocument(
            schema_version=document.schema_version,
            text_md=document.text_md,
            assets=[],
            metadata=document.metadata,
        )
    if detected:
        document.metadata.setdefault("detected_mime", detected)
    return document


def _convert_with_zip(blob: bytes) -> LoadedDocument:
    """Fallback parser that extracts raw text from the DOCX XML payload."""

    assets: List[Asset] = []
    try:
        with ZipFile(io.BytesIO(blob)) as archive:
            data = archive.read("word/document.xml")
            for name in archive.namelist():
                if not name.startswith("word/media/"):
                    continue
                content = archive.read(name)
                mime = mimetypes.guess_type(name)[0]
                asset_name, path = save_asset(content, mime=mime)
                assets.append(Asset(name=asset_name, path=path, sha256=sha256_digest(content)))
                inc("loader.docx.assets")
    except Exception:
        return LoadedDocument(schema_version="v1", text_md="", assets=[], metadata={})

    try:
        root = ET.fromstring(data)
    except Exception:
        return LoadedDocument(schema_version="v1", text_md="", assets=[], metadata={})

    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    body = root.find("w:body", ns)
    if body is None:
        return LoadedDocument(schema_version="v1", text_md="", assets=[], metadata={})

    blocks: List[str] = []
    headings: List[str] = []

    def paragraph_text(node: ET.Element) -> str:
        return "".join((t.text or "") for t in node.findall(".//w:t", ns)).strip()

    for child in body:
        tag = child.tag
        if tag == "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p":
            text = paragraph_text(child)
            if not text:
                continue
            style_node = child.find("w:pPr/w:pStyle", ns)
            style_val = (
                style_node.get(
                    "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}val", ""
                )
                if style_node is not None
                else ""
            )
            style_low = style_val.lower()
            if style_low.startswith("heading"):
                try:
                    level = int("".join(ch for ch in style_val if ch.isdigit()))
                except ValueError:
                    level = 1
                level = min(max(level, 1), 6)
                blocks.append(f"{'#' * level} {text}")
                headings.append(text)
            elif "bullet" in style_low:
                blocks.append(f"- {text}")
            elif "number" in style_low or style_low.startswith("list"):
                blocks.append(f"1. {text}")
            else:
                blocks.append(text)
        elif tag == "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}tbl":
            rows: List[List[str]] = []
            for row in child.findall("w:tr", ns):
                cells = []
                for cell in row.findall("w:tc", ns):
                    cells.append(paragraph_text(cell))
                if any(cells):
                    rows.append(cells)
            if not rows:
                continue
            header = rows[0]
            table_lines = [
                "| " + " | ".join(header) + " |",
                "| " + " | ".join(["---"] * len(header)) + " |",
            ]
            for body_row in rows[1:]:
                table_lines.append("| " + " | ".join(body_row) + " |")
            blocks.append("\n".join(table_lines))

    markdown = _normalise_markdown("\n\n".join(blocks))
    metadata: Dict[str, Any] = {"headings": headings}
    return LoadedDocument(schema_version="v1", text_md=markdown, assets=assets, metadata=metadata)


__all__ = ["load_docx"]
