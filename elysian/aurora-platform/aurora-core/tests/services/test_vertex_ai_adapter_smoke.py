import os

import pytest

from aurora_platform.services.llm_adapters import VertexAIAdapter


@pytest.mark.smoke
@pytest.mark.skipif(
    not os.getenv("RUN_SMOKE_TESTS"),
    reason="Smoke tests desativados. Defina RUN_SMOKE_TESTS=1.",
)
def test_vertex_ai_adapter_smoke():
    project_id = os.getenv("GCP_PROJECT_ID") or os.getenv("AURORA_VERTEX_PROJECT")
    location = os.getenv("GCP_LOCATION") or os.getenv("AURORA_VERTEX_LOCATION") or "us-central1"
    model_name = (
        os.getenv("GCP_MODEL_NAME") or os.getenv("AURORA_VERTEX_MODEL") or "gemini-1.5-flash"
    )
    creds_json = os.getenv("GCP_SERVICE_ACCOUNT_JSON")

    assert project_id, "GCP_PROJECT_ID/AURORA_VERTEX_PROJECT é obrigatório para o smoke test"

    adapter = VertexAIAdapter(
        project_id=project_id,
        location=location,
        model_name=model_name,
        credentials_json=creds_json,
    )

    resp = adapter.generate("Diga 'olá' em uma única palavra.", temperature=0.0, max_tokens=16)
    assert isinstance(resp, dict)
    assert resp.get("provider") == "VertexAI"
    assert resp.get("model_name")
    assert isinstance(resp.get("text"), str)
    assert len(resp.get("text", "")) > 0
