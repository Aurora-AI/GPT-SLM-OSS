# MVP 2 - Runbook de Produção

## Configuração Mínima

```bash
# Observabilidade
AURORA_METRICS_ENABLED=1
AURORA_SLO_P50=0.8
AURORA_SLO_P95=2.5
AURORA_LAT_RECENT_MAX=512

# Segurança (manter desabilitado em produção)
AURORA_SNAPSHOT_ENABLE=0

# Opcional - Qdrant (fallback in-memory se não definido)
QDRANT_URL=http://localhost:6333
```

## Deploy

```bash
# Instalar dependências base
pip install pydantic fastapi uvicorn numpy qdrant-client httpx

# Subir API
poetry run uvicorn aurora.api.app:app --host 0.0.0.0 --port 8080
```

## Validação Pós-Deploy

```bash
# Health check com SLO
curl -s localhost:8080/api/v1/memory/health | jq

# Métricas snapshot
curl -s localhost:8080/api/v1/metrics/snapshot | jq

# Teste básico de memória
curl -X POST localhost:8080/api/v1/memory/ask \
  -H "Content-Type: application/json" \
  -d '{"query": "teste", "k": 3}' | jq
```

## Observabilidade

### Prometheus (se disponível)
- `aurora_rag_requests_total{status="error"}` - Taxa de erro
- `aurora_rag_latency_seconds` - Latências P50/P95
- `aurora_rag_chunks_returned_total` - Throughput

### Alertas Sugeridos
- **Erro > 2% por 10min**
- **P95 > 2.5s por 10min**
- **Health status != "green" por 5min**

## Operações Admin (Ambientes Controlados)

> Requer `AURORA_SNAPSHOT_ENABLE=1`

```bash
# Backfill de documentos
curl -X POST "localhost:8080/api/v1/memory/admin/backfill?path=./docs&ext=*.txt"

# Backup
curl -X POST "localhost:8080/api/v1/memory/admin/snapshot?out_path=/backup/aurora.jsonl"

# Restore
curl -X POST "localhost:8080/api/v1/memory/admin/restore?in_path=/backup/aurora.jsonl"

# Limpeza (7 dias)
curl -X POST "localhost:8080/api/v1/memory/admin/retention?ttl_seconds=604800"
```

## Segurança

- ✅ Admin ops desabilitadas por padrão
- ✅ Fallbacks offline funcionais
- ⚠️ Colocar `/api/v1/memory/admin/*` atrás de auth
- ⚠️ Revisar metadados para não vazar dados sensíveis
