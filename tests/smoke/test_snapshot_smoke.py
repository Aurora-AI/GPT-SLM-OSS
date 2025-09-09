import os, tempfile, pytest
from fastapi.testclient import TestClient
from aurora.api.app import create_app

@pytest.mark.smoke
def test_snapshot_endpoint_guard_and_json():
    app = create_app()
    client = TestClient(app)
    # Guard ativo por padrão (403)
    r = client.post("/api/v1/memory/admin/snapshot")
    assert r.status_code == 403

@pytest.mark.smoke
def test_snapshot_offline_direct_call(tmp_path):
    # chama função direto (sem rota) para validar offline
    from aurora.memory.ops import snapshot_to_jsonl, restore_from_jsonl, backfill_from_dir
    d = tmp_path / "bf"; d.mkdir()
    (d / "a.txt").write_text("texto A", encoding="utf-8")
    (d / "b.txt").write_text("texto B", encoding="utf-8")
    backfill_from_dir(str(d))
    out = tmp_path / "snap.jsonl"
    s = snapshot_to_jsonl(str(out))
    assert s["written"] >= 2
    r = restore_from_jsonl(str(out))
    assert r["restored"] >= 2