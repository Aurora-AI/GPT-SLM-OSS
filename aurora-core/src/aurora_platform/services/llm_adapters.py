
"""Minimal compatibility implementations for LLM adapters.

This file was left empty during consolidation; tests and other modules
expect the following names to be present. Provide lightweight placeholders
so imports succeed and tests can proceed. Replace with full adapter
implementations from artifacts/dupdiff/ when ready.
"""
from typing import Any


class ILLMAdapter:
    """Interface/marker for LLM adapters."""

    def generate(self, prompt: str, **kwargs) -> str:
        raise NotImplementedError()


class BaseAdapter(ILLMAdapter):
    def generate(self, prompt: str, **kwargs) -> str:
        raise NotImplementedError()


class VertexAIAdapter(BaseAdapter):
    def generate(self, prompt: str, **kwargs) -> str:
        raise NotImplementedError("VertexAIAdapter not implemented in shim")


class AzureOpenAIAdapter(BaseAdapter):
    def generate(self, prompt: str, **kwargs) -> str:
        raise NotImplementedError("AzureOpenAIAdapter not implemented in shim")


class DeepSeekAdapter(BaseAdapter):
    def generate(self, prompt: str, **kwargs) -> str:
        raise NotImplementedError("DeepSeekAdapter not implemented in shim")
