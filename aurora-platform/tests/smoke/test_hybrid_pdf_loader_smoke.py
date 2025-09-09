from __future__ import annotations

import pytest

from aurora_platform.ingest import DocQuality
from aurora_platform.ingest import docling_pipeline as dl
from aurora_platform.modules.crawler.ingestion import load_pdf


def _fake_docling_low_text(*args, **kwargs):
    doc = {
        "doc_type": "pdf",
        "text": "x",
        "pages": [{"page_no": 1, "text": ""}, {"page_no": 2, "text": ""}],
        "tables": [],
        "metadata": {"source_path": "/tmp/fake.pdf", "page_count": 2},
    }
    q = DocQuality(pages=2, total_chars=1, avg_chars_per_page=0.5,
                   ocr_suspect=True, reason="avg_chars_pp<200")
    return doc, q


def _fake_ocr_backend(_path: str) -> str:
    return "Texto OCR simulado com conteúdo legível."


def _fake_tables_backend(_path: str):
    return [{"page_no": 2, "table": [["A", "B"], ["1", "2"]]}]


@pytest.mark.smoke
def test_pipeline_hibrido_aciona_ocr_e_consolida(monkeypatch, tmp_path):
    monkeypatch.setattr(dl, "parse_pdf", _fake_docling_low_text, raising=True)
    out = load_pdf(str(tmp_path / "fake.pdf"),
                   ocr_backend=_fake_ocr_backend, table_backend=_fake_tables_backend)
    assert out["doc_type"] == "pdf"
    assert "Texto OCR simulado" in out["text"]
    assert out["tables"] and out["tables"][0]["table"][1] == ["1", "2"]


@pytest.mark.smoke
def test_pipeline_hibrido_sem_ocr_quando_nao_suspeito(monkeypatch, tmp_path):
    def _ok_docling(*args, **kwargs):
        doc = {
            "doc_type": "pdf",
            "text": "Texto suficiente para não acionar OCR.",
            "pages": [{"page_no": 1, "text": "Texto suficiente"}],
            "tables": [],
            "metadata": {"source_path": "/tmp/fake.pdf", "page_count": 1},
        }
        q = DocQuality(pages=1, total_chars=len(doc["text"]), avg_chars_per_page=len(
            doc["text"]), ocr_suspect=False, reason="")
        return doc, q

    monkeypatch.setattr(dl, "parse_pdf", _ok_docling, raising=True)
    out = load_pdf(str(tmp_path / "fake.pdf"),
                   ocr_backend=_fake_ocr_backend, table_backend=lambda p: [])
    assert "não acionar OCR" in out["text"]
