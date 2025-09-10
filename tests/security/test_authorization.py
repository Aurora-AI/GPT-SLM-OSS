"""
Testes de segurança para verificações de autorização.
"""
import pytest
from aurora_platform.services.adapter_factory import AdapterFactory

from aurora_platform.clients.factories.llm_factory import LLMFactory
from aurora_platform.core.security import require_permission


class TestAuthorization:
    """Testes para o sistema de autorização."""

    def test_require_permission_with_valid_context(self):
        """Testa autorização com contexto válido."""
        user_context = {
            "user_id": "test_user",
            "permissions": ["llm:create", "adapter:create"],
            "roles": ["llm_user"]
        }
        
        assert require_permission(user_context, "llm:create") is True
        assert require_permission(user_context, "adapter:create") is True

    def test_require_permission_with_admin_role(self):
        """Testa que admin tem todas as permissões."""
        user_context = {
            "user_id": "admin_user",
            "permissions": [],
            "roles": ["admin"]
        }
        
        assert require_permission(user_context, "llm:create") is True
        assert require_permission(user_context, "adapter:create") is True
        assert require_permission(user_context, "any:permission") is True

    def test_require_permission_without_context(self):
        """Testa negação de acesso sem contexto."""
        assert require_permission(None, "llm:create") is False
        assert require_permission({}, "llm:create") is False

    def test_require_permission_insufficient_permissions(self):
        """Testa negação com permissões insuficientes."""
        user_context = {
            "user_id": "limited_user",
            "permissions": ["read:only"],
            "roles": ["viewer"]
        }
        
        assert require_permission(user_context, "llm:create") is False
        assert require_permission(user_context, "adapter:create") is False

    def test_llm_factory_authorization(self):
        """Testa autorização no LLMFactory."""
        valid_context = {
            "user_id": "test_user",
            "permissions": ["llm:create"],
            "roles": []
        }
        
        # Deve funcionar com contexto válido
        adapter = LLMFactory.get_adapter("phi3", config={}, user_context=valid_context)
        assert adapter is not None
        
        # Deve falhar sem contexto
        with pytest.raises(PermissionError):
            LLMFactory.get_adapter("phi3", config={}, user_context=None)

    def test_adapter_factory_authorization(self):
        """Testa autorização no AdapterFactory."""
        valid_context = {
            "user_id": "test_user",
            "permissions": ["adapter:create"],
            "roles": []
        }
        
        # Deve funcionar com contexto válido
        adapter = AdapterFactory.create_adapter("google", user_context=valid_context)
        assert adapter is not None
        
        # Deve falhar sem contexto
        with pytest.raises(PermissionError):
            AdapterFactory.create_adapter("google", user_context=None)