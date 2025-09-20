from __future__ import annotations

from pathlib import Path

import pytest

from aurora_platform.modules.crawler.ingestion.docx_loader import load_docx
from importlib import util as importlib_util

FIXTURES = Path("tests/crawler/golden/docx")


def _read(path: Path) -> bytes:
    return path.read_bytes()


def _normalise(markdown: str) -> str:
    return "\n".join(line.rstrip() for line in markdown.replace("\r\n", "\n").split("\n")).strip()


@pytest.mark.parametrize(
    "fixture",
    [
        ("table-list-images.docx", "table-list-images.expected.md"),
        ("headings-numbered.docx", "headings-numbered.expected.md"),
    ],
)
def test_docx_markdown_matches_golden(fixture):
    docx_name, expected_name = fixture
    blob = _read(FIXTURES / docx_name)
    expected = (FIXTURES / expected_name).read_text(encoding="utf-8")

    document = load_docx(blob)

    has_magic = importlib_util.find_spec("magic") is not None
    assert document.schema_version == "v1"
    assert _normalise(document.text_md) == _normalise(expected)
    if has_magic:
        assert document.metadata.get("detected_mime")

    if docx_name == "table-list-images.docx":
        # Image embedded should be saved as asset (deduped by sha256 filename)
        assert document.assets, "expected at least one asset for document with embedded image"
        for asset in document.assets:
            assert asset.name.endswith(('.png', '.jpg', '.jpeg', '.gif', '.bin'))
            assert Path(asset.path).exists()
    else:
        # Simpler fixtures may not contain assets but metadata should exist
        assert "headings" in document.metadata


def test_docx_fallback_without_markitdown(monkeypatch):
    import aurora_platform.modules.crawler.ingestion.docx_loader as loader

    monkeypatch.setattr(loader, "_MARKITDOWN_AVAILABLE", False)

    def boom(_: bytes):  # pragma: no cover - exercised in fallback test
        raise RuntimeError("markitdown missing")

    monkeypatch.setattr(loader, "_convert_with_markitdown", boom)
    doc = loader.load_docx(_read(FIXTURES / "headings-numbered.docx"))
    assert doc.text_md
    has_magic = importlib_util.find_spec("magic") is not None
    if has_magic:
        assert doc.metadata.get("detected_mime")
    assert doc.schema_version == "v1"
