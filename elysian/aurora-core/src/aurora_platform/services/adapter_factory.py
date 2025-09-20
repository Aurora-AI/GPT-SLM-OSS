# src/aurora_platform/services/adapter_factory.py

from aurora_platform.core.security import require_permission

from .llm_adapters import (
    AzureOpenAIAdapter,
    DeepSeekAdapter,
    ILLMAdapter,
    VertexAIAdapter,
)


class AdapterFactory:
    """
    Fábrica responsável por criar a instância correta do adaptador de LLM
    com base no nome do provedor.
    """

    @staticmethod
    def create_adapter(provider_name: str, user_context=None) -> ILLMAdapter:
        # Verificação de autorização explícita
        if not user_context or not require_permission(user_context, "adapter:create"):
            raise PermissionError("Acesso negado: permissão 'adapter:create' requerida")
        provider_name = provider_name.lower()
        if provider_name == "google":
            return VertexAIAdapter()
        elif provider_name == "azure":
            return AzureOpenAIAdapter()
        elif provider_name == "deepseek":
            return DeepSeekAdapter()
        else:
            raise ValueError(
                f"Provedor de LLM desconhecido: '{provider_name}'. "
                f"Os provedores suportados são: google, azure, deepseek."
            )
