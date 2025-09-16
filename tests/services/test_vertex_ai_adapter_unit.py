# -*- coding: utf-8 -*-
"""
Unitários SEM rede para o VertexAIAdapter.
Cobrem caminhos de sucesso e erros mapeados (rate-limit/transient/auth).
"""
import pytest

from aurora_platform.services.llm_adapters import VertexAIAdapter
from aurora_platform.services.llm_errors import (
    AuroraAuthError,
    AuroraRateLimitError,
    AuroraTransientError,
)


class _FakeGenAIClient:
    def __init__(self, mode: str = "ok"):
        self.mode = mode

    class GenerativeModel:
        def __init__(self, name):
            self.name = name

        def generate_content(self, prompt):
            # Será substituído nos testes via monkeypatch
            raise NotImplementedError("bind in test")


def _bind_model(client, fn):
    # monkeypatching mínimo do método para simular respostas
    client.GenerativeModel.generate_content = fn  # type: ignore[attr-defined]


def test_success_path(monkeypatch):
    a = VertexAIAdapter()
    # injeta cliente fake tipo "genai"
    monkeypatch.setattr(a, "_client_type", "genai", raising=False)
    fake = _FakeGenAIClient()

    # retorno feliz
    def ok_fn(self, prompt):  # type: ignore[no-redef]
        class R:
            text = "ok"
            finish_reason = "stop"
            usage_metadata = {"total_tokens": 42}

        return R()

    _bind_model(fake, ok_fn)
    monkeypatch.setattr(a, "_client", fake, raising=False)
    out = a.generate("ping")
    assert out["text"] == "ok"
    assert out["provider"] == "VertexAI"
    assert out["model_name"]


def test_rate_limit(monkeypatch):
    a = VertexAIAdapter()
    monkeypatch.setattr(a, "_client_type", "genai", raising=False)
    fake = _FakeGenAIClient()

    def rl_fn(self, prompt):  # type: ignore[no-redef]
        raise RuntimeError("rate limit exceeded")

    _bind_model(fake, rl_fn)
    a._client = fake
    with pytest.raises(AuroraRateLimitError):
        a.generate("ping", timeout=1)


def test_transient(monkeypatch):
    a = VertexAIAdapter()
    monkeypatch.setattr(a, "_client_type", "genai", raising=False)
    fake = _FakeGenAIClient()

    def tr_fn(self, prompt):  # type: ignore[no-redef]
        raise RuntimeError("deadline exceeded")

    _bind_model(fake, tr_fn)
    a._client = fake
    with pytest.raises(AuroraTransientError):
        a.generate("ping", timeout=1)


def test_auth(monkeypatch):
    a = VertexAIAdapter()
    # força caminho de cliente inexistente
    monkeypatch.setattr(a, "_client", None, raising=False)
    monkeypatch.setattr(a, "_client_type", "unknown", raising=False)
    with pytest.raises(AuroraAuthError):
        a.generate("ping")
