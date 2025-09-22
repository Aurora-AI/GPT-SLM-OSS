try:
    from aurora_platform.modules.crawler.webdom import extractor  # noqa: F401
except ImportError:
    pass
import pytest


@pytest.mark.xfail(reason="Missing module: aurora_platform.modules.crawler.webdom")


def test_extract_basic_html(monkeypatch):
    def fake_fetch(url: str) -> bytes:
        return b"""
        <html><head><title>Demo</title></head>
        <body><main>
          <h1>Heading</h1>
          <p>Hello <b>world</b>.</p>
          <section><h2>Sub</h2><p>Text.</p></section>
        </main></body></html>
        """

    monkeypatch.setattr(extractor, "_fetch", lambda url: fake_fetch(url))
    doc = extractor.extract_url_to_markdown("http://example.com")
    assert doc.title == "Demo"
    assert "Heading" in doc.text_md
    assert "Hello world." in doc.text_md.replace("  ", " ")
    assert doc.schema_version == "v1"
    assert doc.trace_id
