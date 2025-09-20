# Parsing Híbrido (Docling + OCR + Tabelas)

## Visão Geral
Adotamos um pipeline em cascata:
1. **Docling (primário):** converte PDFs/Office em representação estruturada (texto por página, metadados).
2. **Detecção de Qualidade (heurística):** se `avg_chars_per_page < AURORA_DOC_QUAL_MIN_CHARS_PER_PAGE` (default: 200) **ou**
   `total_chars < AURORA_DOC_QUAL_MIN_TOTAL` (default: 500) para PDFs com 2+ páginas, marcamos **OCR-suspect**.
3. **Fallback OCR:** ativado automaticamente para PDFs **suspeitos** (LLMWhisperer preferencial; fallback a `pytesseract+pdf2image`).
4. **Tabelas de alta precisão:** sempre extraídas com **pdfplumber** e anexadas ao resultado.
5. **Consolidação:** mantemos a estrutura Docling, enriquecendo o texto com OCR quando aplicável e adicionando tabelas como `tables`.

## Formato Canônico de Saída
```json
{
  "doc_type": "pdf|docx|xlsx",
  "text": "…",
  "pages": [{"page_no": 1, "text": "…"}],
  "tables": [{"page_no": 2, "table": [["h1","h2"],["v1","v2"]]}],
  "metadata": {"source_path": "...", "page_count": 10}
}
```

## Variáveis de Ambiente

* `AURORA_DOC_QUAL_MIN_CHARS_PER_PAGE` (default **200**)
* `AURORA_DOC_QUAL_MIN_TOTAL` (default **500**)

## Dependências

* Primário: **Docling**
* OCR: **LLMWhisperer** (preferido) → fallback: `pytesseract`, `pdf2image`
* Tabelas: **pdfplumber**
* Web (DOM/JS): **Playwright**

## Observações Operacionais

* Os loaders suportam **injeção de backends** em testes (ex.: OCR simulado).
* Em CI “magro”, os smokes não exigem as libs pesadas; os testes validam **orquestração e heurística**.
