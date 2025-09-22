from fastapi import FastAPI

# Minimal shim used by tests in this environment. The real application lives
# elsewhere in the full project; this lightweight app is only to satisfy
# imports in `elysian/aurora-core/tests/conftest.py` so we can run unit/integration
# tests in isolation.

app = FastAPI(title="aurora_platform (test-shim)")


@app.get("/")
def _root():
    return {"ok": True}
