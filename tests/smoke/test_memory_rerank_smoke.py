import pytest
from fastapi.testclient import TestClient

from aurora.api.app import create_app
from aurora.memory.models import IngestedDocument
from aurora.memory.rag_pipeline import index_document


@pytest.mark.smoke
def test_memory_ask_rerank_filters_highlights_smoke():
    # seed com metadados
    doc = IngestedDocument(
        doc_id="smoke-doc-002",
        title="RAG e Reranqueamento",
        text="Este documento descreve estratégias de RAG e re-ranking com CrossEncoder e fallbacks.",
        url="https://example.org/rerank",
        metadata={"source": "smoke", "year": 2025},
    )
    index_document(doc)

    app = create_app()
    client = TestClient(app)

    payload = {"query": "estratégias de re-ranking no RAG", "k": 3, "filters": {"source": "smoke"}}
    r = client.post("/api/v1/memory/ask", json=payload)
    assert r.status_code == 200, r.text
    data = r.json()
    assert "results" in data and isinstance(data["results"], list)
    if data["results"]:
        first = data["results"][0]
        # campos opcionais; presence check de chaves
        assert "score_vector" in first
        assert "score_rerank" in first
        assert "highlights" in first
