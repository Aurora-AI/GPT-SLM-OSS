from __future__ import annotations

import os
from pathlib import Path

import pytest


# Criar um DOCX sintético para teste
@pytest.fixture(scope="module")
def sample_docx(tmp_path_factory):
    from docx import Document
    p = tmp_path_factory.mktemp("docx") / "sample.docx"
    d = Document()
    d.add_heading("Relatório Aurora", level=1)
    d.add_paragraph(
        "Este é um documento de teste para validação do DocxLoader.")
    d.add_paragraph("Linha 2 — conteúdo adicional.")
    d.save(p)
    return p


def test_docx_loader_markitdown(sample_docx):
    from aurora_platform.modules.crawler.loaders.docx_loader import DocxLoader
    loader = DocxLoader(extra_meta={"testcase": "docx"})
    docs = loader.load(str(sample_docx))
    assert len(docs) == 1
    doc = docs[0]
    assert "Relatório Aurora" in doc.content_markdown
    assert doc.metadata["loader"] == "markitdown"
    assert doc.sha256 and len(doc.sha256) == 64


def test_docling_pipeline_file_url(tmp_path):
    # Gerar HTML local que simula uma "URL complexa"
    html = tmp_path / "complexo.html"
    html.write_text(
        """<!doctype html><html><head><title>Aurora</title></head>
        <body><h1>Crawler Cognitivo</h1><p>Teste de pipeline Docling.</p>
        <section><h2>Seção A</h2><p>Parágrafo A1</p><p>Parágrafo A2</p></section>
        </body></html>""",
        encoding="utf-8"
    )
    url = f"file://{html}"

    from aurora_platform.ingest.docling_pipeline import run_pipeline
    chunks = run_pipeline(url, max_tokens=120, overlap_tokens=20, extra_meta={
                          "testcase": "docling"})
    assert len(chunks) >= 1
    c0 = chunks[0]
    assert c0.metadata.get("loader") == "docling"
    assert c0.metadata.get("chunk_index") == 0
    assert c0.doc_sha256 and len(c0.doc_sha256) == 64
