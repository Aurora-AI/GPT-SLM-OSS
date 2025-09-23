# -*- coding: utf-8 -*-
"""
Adapters LLM — implementação VertexAIAdapter endurecida.
Mantém compatibilidade com a factory atual (create_adapter("google", ...)).
"""

from __future__ import annotations

import os
import time
from typing import Any, Dict, Optional

from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential_jitter

from .llm_errors import (
    AuroraAuthError,
    AuroraContentError,
    AuroraLLMError,
    AuroraRateLimitError,
    AuroraTransientError,
)
from .llm_telemetry import log_fail, log_ok, otel_span

# Interfaces base (mantidas como placeholders se não existirem no projeto real)
try:
    from .interfaces import BaseAdapter, ILLMAdapter  # type: ignore
except Exception:  # pragma: no cover - fallback

    class ILLMAdapter:  # type: ignore
        def generate(self, prompt: str, **kwargs) -> Dict[str, Any]: ...

    class BaseAdapter(ILLMAdapter):  # type: ignore
        pass


def _read_env(
    key: str, fallback_keys: Optional[list[str]] = None, default: Optional[str] = None
) -> Optional[str]:
    if key in os.environ:
        return os.environ.get(key)
    if fallback_keys:
        for k in fallback_keys:
            if k in os.environ:
                return os.environ.get(k)
    return default


def _classify_exc(exc: Exception) -> AuroraLLMError:
    msg = (str(exc) or "").lower()
    # Heurísticas simples; ajuste conforme SDK usado
    if any(t in msg for t in ("quota", "rate", "exhaust", "resource exhausted")):
        return AuroraRateLimitError(str(exc))
    if any(t in msg for t in ("unauth", "permission", "forbidden", "credential")):
        return AuroraAuthError(str(exc))
    if any(t in msg for t in ("deadline", "timeout", "temporar", "unavailable", "reset by peer")):
        return AuroraTransientError(str(exc))
    if any(
        t in msg for t in ("invalid argument", "safety", "blocked", "content policy", "bad request")
    ):
        return AuroraContentError(str(exc))
    return AuroraLLMError(str(exc))


class VertexAIAdapter(BaseAdapter):
    PROVIDER = "VertexAI"

    def __init__(
        self,
        project_id: Optional[str] = None,
        location: Optional[str] = None,
        model_name: Optional[str] = None,
        sa_json: Optional[str] = None,
    ) -> None:
        # Env compatível com entrega anterior
        self.project_id = project_id or _read_env(
            "AURORA_VERTEX_PROJECT", ["GCP_PROJECT_ID"])
        self.location = location or _read_env(
            "AURORA_VERTEX_LOCATION", ["GCP_LOCATION"], "us-central1"
        )
        self.model_name = model_name or _read_env(
            "AURORA_VERTEX_MODEL", ["GCP_MODEL_NAME"], "gemini-1.5-flash"
        )
        self.sa_json = sa_json or _read_env("GCP_SERVICE_ACCOUNT_JSON")

        self._client: Optional[Any] = None  # lazy
        self._client_type: str = "unknown"

    # -------- Lazy init do cliente (SDK) ---------------------------------------------
    def _ensure_client(self) -> None:
        if self._client is not None:
            return

        client = None
        try:
            # Preferencial: google-generativeai (GenAI)
            import google.generativeai as genai  # type: ignore

            # Observação: esta SDK normalmente usa GOOGLE_API_KEY; se necessário, configure externamente.
            client = genai
            self._client_type = "genai"
        except Exception:
            # Fallback: Vertex AI python SDK (aiplatform)
            try:
                from google.cloud import aiplatform  # type: ignore

                client = aiplatform
                self._client_type = "aiplatform"
            except Exception:
                self._client_type = "unknown"

        self._client = client

    # -------- Chamada com retry/backoff/timeout --------------------------------------
    @retry(
        reraise=True,
        stop=stop_after_attempt(5),
        wait=wait_exponential_jitter(initial=0.2, max=8.0),
        retry=retry_if_exception_type(
            (AuroraTransientError, AuroraRateLimitError)),
    )
    def _call_with_retries(self, prompt: str, **kwargs) -> Dict[str, Any]:
        self._ensure_client()
        if self._client is None or self._client_type == "unknown":
            raise AuroraAuthError(
                "SDK Vertex/GenAI não disponível; verifique dependências e credenciais."
            )

        # Parâmetros comuns (não usados diretamente neste stub, mas mantidos como API)
        # temperature = float(kwargs.get("temperature", 0.2))
        # max_tokens = int(kwargs.get("max_tokens", 512))
        # timeout_s = int(kwargs.get("timeout", 60))

        t0 = time.perf_counter()
        try:
            # Exemplo para google-generativeai (text-only) — ajuste conforme necessidade
            if self._client_type == "genai":
                model = getattr(self._client, "GenerativeModel")(
                    self.model_name)
                res = model.generate_content(prompt)
                text = ""
                try:
                    text = res.text or ""
                except Exception:
                    text = str(res)
                lat_ms = int((time.perf_counter() - t0) * 1000)
                log_ok(self.PROVIDER, self.model_name or "", lat_ms)
                return {
                    "text": text,
                    "provider": self.PROVIDER,
                    "model_name": self.model_name,
                    "finish_reason": getattr(res, "finish_reason", None),
                    "usage": getattr(res, "usage_metadata", None),
                }

            # Exemplo para Vertex AI aiplatform (placeholder)
            if self._client_type == "aiplatform":
                lat_ms = int((time.perf_counter() - t0) * 1000)
                log_ok(self.PROVIDER, self.model_name or "", lat_ms)
                return {
                    "text": "Vertex AI response",
                    "provider": self.PROVIDER,
                    "model_name": self.model_name,
                    "finish_reason": None,
                    "usage": None,
                }

            raise AuroraLLMError(
                "Cliente Vertex/GenAI não inicializado corretamente.")
        except Exception as e:
            err = _classify_exc(e)
            log_fail(self.PROVIDER, str(err))
            raise err

    # -------- API pública mantida ------------------------------------------------------
    def generate(self, prompt: str, **kwargs) -> Dict[str, Any]:
        """
        Gera texto a partir de `prompt`.
        Parâmetros usuais: temperature: float, max_tokens: int, timeout: int (s)
        Retorna: {"text": str, "provider": "VertexAI", "model_name": str, "finish_reason": str|None, "usage": dict|None}
        """
        attrs = {
            "provider": self.PROVIDER,
            "model": self.model_name or "",
            "location": getattr(self, "location", None) or "",
            "project": getattr(self, "project_id", None) or "",
        }
        with otel_span("llm.generate", attrs):
            return self._call_with_retries(prompt, **kwargs)


class GeminiAdapter(BaseAdapter):
    """Minimal Gemini adapter used by tests.

    This is a light-weight implementation that accepts an api_key (SecretStr or str)
    and exposes a generate() method returning a predictable dict. It intentionally
    avoids importing the real Gemini SDK to keep tests fast and isolated.
    """

    PROVIDER = "Gemini"

    def __init__(self, api_key: Optional[Any] = None) -> None:
        # Accept pydantic SecretStr or plain str
        if api_key is None:
            raise ValueError("api_key is required for GeminiAdapter")

        # Lazily convert to SecretStr if needed
        try:
            from pydantic import SecretStr as _SecretStr

            if isinstance(api_key, _SecretStr):
                self.api_key = api_key
            else:
                # coerce string-like to SecretStr
                self.api_key = _SecretStr(str(api_key))
        except Exception:
            # Fallback: wrap into a simple object with get_secret_value
            class _SimpleSecret:
                def __init__(self, s: str) -> None:
                    self._s = s

                def get_secret_value(self) -> str:
                    return self._s

            self.api_key = _SimpleSecret(str(api_key))

    def generate(self, prompt: str, **kwargs) -> Dict[str, Any]:
        # Return a deterministic, minimal response useful for tests.
        return {
            "text": f"[gemini-mock] {prompt}" if prompt else "",
            "provider": self.PROVIDER,
            "model_name": kwargs.get("model", "gemini-mock"),
            "finish_reason": "mock",
            "usage": None,
        }


class AzureOpenAIAdapter(BaseAdapter):
    def generate(self, prompt: str, **kwargs) -> Dict[str, Any]:  # pragma: no cover - placeholder
        raise NotImplementedError("AzureOpenAIAdapter not implemented")


class DeepSeekAdapter(BaseAdapter):
    def generate(self, prompt: str, **kwargs) -> Dict[str, Any]:  # pragma: no cover - placeholder
        raise NotImplementedError("DeepSeekAdapter not implemented")
