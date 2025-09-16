# Gem Legacy Router

Consumes `gem.command.legacy_router`, forwards payload to legacy FastAPI and publishes `gem.result.legacy_router`.

Env vars:
- KAFKA_BROKERS (default localhost:9092)
- LEGACY_BASE_URL (default http://localhost:8000)

Usage:

```bash
export KAFKA_BROKERS=localhost:9092
export LEGACY_BASE_URL=http://localhost:8000
npm ci
npm run dev
```
