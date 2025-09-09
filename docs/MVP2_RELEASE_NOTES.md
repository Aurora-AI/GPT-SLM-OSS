# MVP 2 - Release Notes v0.2.0

## 🎯 Objetivo Alcançado
Sistema de Memória Ativa completo com RAG, reranking, observabilidade e operações de produção.

## 🚀 Funcionalidades Principais

### F1: Memória Ativa (RAG Core)
- ✅ Sistema RAG com embeddings e busca vetorial
- ✅ Chunking inteligente com overlap
- ✅ Fallbacks offline (hash-based embeddings, in-memory store)
- ✅ Suporte Qdrant + fallback in-memory

### F2: Reranker + Filtros + Highlights  
- ✅ CrossEncoder para reranking (com fallback léxico)
- ✅ Filtros por metadados (igualdade simples)
- ✅ Sistema de highlights com detecção de termos
- ✅ Scores separados (vector + rerank)

### F3: Observabilidade & Métricas
- ✅ Métricas Prometheus + fallback JSON
- ✅ Latências por estágio (embed, search, rerank)
- ✅ Contadores de negócio (requests, docs, chunks)
- ✅ Endpoints `/metrics` e `/api/v1/metrics/snapshot`

### F4: Hardening de Produção
- ✅ Backfill de documentos (arquivos/pastas)
- ✅ Snapshot/Restore em JSONL
- ✅ Retenção por TTL (`ingested_at`)
- ✅ SLO Health com P50/P95 em tempo real
- ✅ Operações admin protegidas por feature flag

## 📊 Endpoints Disponíveis

### Core
- `POST /api/v1/memory/ask` - Consultas RAG
- `POST /api/v1/memory/index` - Indexação de documentos
- `GET /api/v1/memory/health` - Health check com SLO

### Observabilidade  
- `GET /metrics` - Métricas Prometheus
- `GET /api/v1/metrics/snapshot` - Métricas JSON

### Admin (requer `AURORA_SNAPSHOT_ENABLE=1`)
- `POST /api/v1/memory/admin/backfill` - Ingestão em lote
- `POST /api/v1/memory/admin/snapshot` - Backup vetores
- `POST /api/v1/memory/admin/restore` - Restore vetores  
- `POST /api/v1/memory/admin/retention` - Limpeza TTL

## 🔧 Configuração

### Dependências Base (obrigatórias)
```bash
pip install pydantic fastapi uvicorn numpy qdrant-client httpx
```

### Extras Opcionais (dev)
```bash
pip install sentence-transformers  # embeddings reais + reranker
pip install prometheus-client      # métricas Prometheus
```

### Variáveis de Ambiente
```bash
# Observabilidade
AURORA_METRICS_ENABLED=1
AURORA_SLO_P50=0.8
AURORA_SLO_P95=2.5

# Admin (produção: manter 0)
AURORA_SNAPSHOT_ENABLE=0

# Opcional
QDRANT_URL=http://localhost:6333
AURORA_EMBED_MODEL=all-MiniLM-L6-v2
```

## 🧪 Validação

### Smoke Tests
```bash
poetry run pytest -q -k smoke
# 7 passed, 2 skipped
```

### Health Check
```bash
curl -s localhost:8080/api/v1/memory/health
# {"status": "green", "slo": {...}, "latency_recent": {...}}
```

## 🛡️ Segurança & Produção

- ✅ Operações admin desabilitadas por padrão
- ✅ Fallbacks offline para todos os componentes
- ✅ Validação E2E com probe automático
- ✅ Métricas sem vazamento de dados sensíveis
- ⚠️ Recomendado: auth nas rotas admin em produção

## 📈 Métricas & SLO

### SLO Padrão
- P50 ≤ 0.8s
- P95 ≤ 2.5s  
- Taxa de erro < 2%

### Métricas Disponíveis
- `aurora_rag_requests_total` - Requests por status
- `aurora_rag_latency_seconds` - Latências end-to-end
- `aurora_rag_stage_seconds` - Latências por estágio
- `aurora_rag_docs_considered_total` - Docs processados
- `aurora_rag_chunks_returned_total` - Chunks retornados

## 🔄 Próximos Passos (MVP 3)
- Coleções por domínio
- Filtros avançados (ranges, datas, tags)
- UI de exploração com highlights
- Re-ranking pesado opcional