import os
import tempfile
import pytest


@pytest.mark.xfail(reason="Missing module: aurora_platform.modules.crawler.ingest")


def test_markit_pipeline_markdown(monkeypatch):
    class _Image:
        def __init__(self):
            self.bytes = b"img"
            self.ext = "png"
            self.mime_type = "image/png"

    class _Result:
        def __init__(self):
            self.text_content = "# Title\n\nBody"
            self.title = "Title"
            self.headings = []
            self.images = [_Image()]

    class _MID:
        def convert(self, payload):  # pragma: no cover - exercised via call
            return _Result()

    import aurora_platform.modules.crawler.ingest.markit_pipeline as pipeline

    monkeypatch.setattr(pipeline, "_MID_OK", True)
    monkeypatch.setattr(pipeline, "MarkItDown", _MID)

    with tempfile.NamedTemporaryFile("wb", suffix=".docx", delete=False) as handle:
        handle.write(b"docxbytes")
        path = handle.name

    try:
        result = pipeline.convert_file_to_markdown(path)
    finally:
        os.unlink(path)

    assert result.schema_version == "v1"
    assert result.text_md.startswith("# Title")
    assert len(result.assets) == 1
    assert result.mime in (
        "application/octet-stream",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
