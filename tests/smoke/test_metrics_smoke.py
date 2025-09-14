import pytest
from fastapi.testclient import TestClient

from aurora.api.app import create_app
from aurora.memory.models import IngestedDocument
from aurora.memory.rag_pipeline import index_document


@pytest.mark.smoke
def test_metrics_snapshot_after_ask():
    # Seed mínimo
    doc = IngestedDocument(
        doc_id="smoke-doc-metrics",
        title="Obs & Métricas",
        text="Doc para acionar métricas no pipeline RAG.",
        url="https://example.org/metrics",
        metadata={"source": "smoke"},
    )
    index_document(doc)

    app = create_app()
    client = TestClient(app)

    # 1) Faz uma consulta para gerar métricas
    payload = {"query": "métricas no pipeline RAG", "k": 2}
    r = client.post("/api/v1/memory/ask", json=payload)
    assert r.status_code == 200, r.text

    # 2) Snapshot JSON sempre disponível
    m = client.get("/api/v1/metrics/snapshot")
    assert m.status_code == 200
    data = m.json()
    assert "counters" in data and "histograms" in data
    # checa contadores conhecidos
    counters = data["counters"]
    assert "aurora_rag_requests_total" in counters
    assert "aurora_rag_chunks_returned_total" in counters
