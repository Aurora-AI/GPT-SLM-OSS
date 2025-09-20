# -*- coding: utf-8 -*-
"""
Exceções padronizadas para adapters LLM na Aurora.
"""


class AuroraLLMError(Exception):
    """Erro genérico em chamadas LLM."""


class AuroraTransientError(AuroraLLMError):
    """Erros temporários (rede/timeouts) que merecem retry."""


class AuroraRateLimitError(AuroraLLMError):
    """Quota/rate-limit excedido (retry com backoff)."""


class AuroraAuthError(AuroraLLMError):
    """Credenciais inválidas/permissão negada."""


class AuroraContentError(AuroraLLMError):
    """Entrada inválida, safety blocks, etc. (não-retry)."""
