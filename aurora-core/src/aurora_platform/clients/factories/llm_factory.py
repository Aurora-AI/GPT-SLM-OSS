from aurora_platform.clients.adapters.llm_phi3_adapter import LLMPhi3Adapter
from aurora_platform.core.security import require_permission


class LLMFactory:
    """
    Fábrica para instanciar adaptadores de LLM.
    """

    @staticmethod
    def get_adapter(adapter_name: str, config=None, user_context=None):
        # Verificação de autorização explícita
        if not user_context or not require_permission(user_context, "llm:create"):
            raise PermissionError("Acesso negado: permissão 'llm:create' requerida")
        
        if adapter_name == "phi3":
            return LLMPhi3Adapter(config)
        # Futuramente: adicionar outros adaptadores (Azure, Vertex, etc)
        raise ValueError(f"Adapter '{adapter_name}' não suportado.")
