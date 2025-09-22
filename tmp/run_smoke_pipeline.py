import os
import tempfile

from aurora_platform.ingest.docling_pipeline import run_pipeline
from aurora_platform.modules.crawler.loaders.docx_loader import DocxLoader
from docx import Document

# create a small docx
fd, path = tempfile.mkstemp(suffix='.docx')
os.close(fd)
doc = Document()
doc.add_paragraph('Hello world ' * 200)
doc.save(path)
print('Wrote docx to', path)

# use DocxLoader
loader = DocxLoader()
docs = loader.load(path, source=f'file://{path}')
print('DocxLoader produced', len(docs), 'documents')
for d in docs:
    print('doc sha256:', d.sha256, 'len content:', len(d.content_markdown))

# run pipeline (should accept max_tokens/overlap_tokens)
chunks = run_pipeline(f'file://{path}', max_tokens=120,
                      overlap_tokens=20, extra_meta={'testcase': 'docling'})
print('Pipeline produced', len(chunks), 'chunks')
for i, c in enumerate(chunks[:3]):
    print(i, c.id, 'order', c.order, 'len', len(c.content))

# cleanup
try:
    os.unlink(path)
except Exception:
    pass
