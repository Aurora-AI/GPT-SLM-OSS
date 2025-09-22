from __future__ import annotations

import json
from pathlib import Path

from aurora_platform.ingest.docling_pipeline import extract_with_docling

FIXTURES = Path("tests/crawler/golden/pdf")


def test_pdf_tables_and_assets(tmp_path):
    pdf_bytes = (FIXTURES / "tables-ocr.pdf").read_bytes()
    result = extract_with_docling(pdf_bytes, emit_assets=True, emit_tables_csv=True)

    assert isinstance(result["text_md"], str)
    assert isinstance(result["tables"], list)
    assert isinstance(result["assets"], list)

    for table in result["tables"]:
        assert set(table.keys()) >= {"csv_path", "rows", "cols", "sha256"}
        assert Path(table["csv_path"]).exists()

    for asset in result["assets"]:
        assert set(asset.keys()) >= {"name", "path", "sha256"}
        assert Path(asset["path"]).exists()

    expected = json.loads(
        (FIXTURES / "tables-ocr.expected.tables.json").read_text(encoding="utf-8")
    )
    assert len(result["tables"]) >= expected.get("min_tables", 1)
