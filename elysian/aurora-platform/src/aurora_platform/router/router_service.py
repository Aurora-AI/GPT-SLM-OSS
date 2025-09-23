import asyncio
import importlib
import logging
import re
import types
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

# --- logging simples (stdout) ---
logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("aurora.router")


def _sanitize_for_log(value: str) -> str:
    """Sanitiza strings para prevenir log injection."""
    if not isinstance(value, str):
        value = str(value)
    # Remove caracteres de controle e quebras de linha
    return re.sub(r"[\r\n\t\x00-\x1f\x7f-\x9f]", "_", value)


app = FastAPI(title="AuroraRouter Capabilities API")


class InvokeRequest(BaseModel):
    capability_id: str
    payload: Dict[str, Any] = Field(default_factory=dict)
    # legacy compatibility: alguns clientes usam `input` em vez de `payload`
    input: Optional[Dict[str, Any]] = None
    timeout_ms: Optional[int] = Field(default=5000)


def _registry_path() -> Path:
    return Path(__file__).parent / "capabilities_registry.yaml"


def load_registry() -> Dict[str, Any]:
    p = _registry_path()
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def find_capability(cap_id: str) -> Optional[Dict[str, Any]]:
    reg = load_registry()
    for c in (reg or {}).get("capabilities", []):
        if c.get("id") == cap_id:
            return c
    return None


def _validate_required(payload: Dict[str, Any], required: List[str]) -> None:
    missing = [k for k in required if k not in payload]
    if missing:
        raise HTTPException(
            status_code=400, detail=f"Campos obrigatórios ausentes: {missing}")


def _allowed_module(module: str, registry: Dict[str, Any]) -> bool:
    """Verifica se o módulo pedido está presente no registry e tem prefixo seguro.

    - Somente módulos que comecem com 'src.' são permitidos.
    - O módulo deve aparecer como entrypoint no registry para prevenir imports arbitrários.
    """
    if not module or not module.startswith("src."):
        return False
    # Evitar caracteres suspeitos
    if ".." in module or "." not in module:
        return False
    # Construir lista de módulos permitidos a partir do registry
    for c in (registry or {}).get("capabilities", []):
        entry = c.get("entrypoint") or {}
        if entry.get("module") == module:
            return True
    return False


async def _dispatch_internal_python(module: str, func: str, payload: Dict[str, Any]) -> Any:
    # Security: validate module against registry allow-list before importing
    registry = load_registry()
    if not _allowed_module(module, registry):
        raise HTTPException(
            status_code=403, detail=f"Módulo '{module}' não é permitido para importação dinâmica")

    try:
        mod = importlib.import_module(module)
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Falha ao importar módulo '{module}': {e}")
    fn = getattr(mod, func, None)
    if fn is None:
        raise HTTPException(
            status_code=500, detail=f"Função '{func}' não encontrada em '{module}'")
    # If the attribute is a bound method (common when tests create instance
    # objects with functions declared on the class), unwrap to the underlying
    # function so we don't accidentally pass an implicit `self` positional
    # argument to a function that expects only keyword args.
    if isinstance(fn, types.MethodType) and getattr(fn, "__self__", None) is not None:
        target_fn = fn.__func__
    else:
        target_fn = fn

    if asyncio.iscoroutinefunction(target_fn):
        # If the target is a coroutine function, call it directly with kwargs.
        return await target_fn(**payload)

    loop = asyncio.get_running_loop()

    # Define a tolerant worker that accepts any positional/keyword args the
    # executor might pass and forwards only the prepared payload to the
    # target function. This avoids TypeError when the executor (or a test
    # harness) supplies an unexpected positional argument.
    def _worker(*_args, **_kwargs):
        return target_fn(**payload)

    return await loop.run_in_executor(None, _worker)


@app.get("/capabilities")
def list_capabilities():
    reg = load_registry()
    return reg


@app.post("/invoke")
async def invoke(req: InvokeRequest):
    # suporte ao campo legado `input`
    if req.input and not req.payload:
        req.payload = req.input

    cap = find_capability(req.capability_id)
    if not cap:
        raise HTTPException(
            status_code=404,
            detail={"error": "capability_not_found",
                    "capability_id": req.capability_id},
        )

    input_schema = cap.get("input_schema") or {}
    required = input_schema.get("required") or []
    _validate_required(req.payload, required)

    transport = cap.get("transport")
    timeout_sec = (req.timeout_ms or 5000) / 1000.0

    log.info(
        "Invocando capability id=%s transport=%s timeout=%.3fs",
        _sanitize_for_log(req.capability_id),
        _sanitize_for_log(transport or ""),
        timeout_sec,
    )

    if transport == "internal_python":
        entry = cap.get("entrypoint") or {}
        module = entry.get("module")
        function = entry.get("function")
        if not module or not function:
            raise HTTPException(
                status_code=500, detail="entrypoint.module/function ausentes no registry")
        try:
            result = await asyncio.wait_for(
                _dispatch_internal_python(module, function, req.payload),
                timeout=timeout_sec,
            )
        except asyncio.TimeoutError:
            raise HTTPException(status_code=504, detail="Invoke timeout")
    else:
        raise HTTPException(
            status_code=400,
            detail={"error": "unsupported_transport", "transport": transport},
        )

    return {"capability_id": req.capability_id, "result": result}


@app.get("/healthz")
def healthz():
    return {"ok": True}
