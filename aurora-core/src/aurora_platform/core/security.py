"""
Módulo de segurança para verificações de autorização.
"""
import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


def require_permission(user_context: Optional[Dict[str, Any]], permission: str) -> bool:
    """
    Verifica se o contexto do usuário possui a permissão requerida.
    
    Args:
        user_context: Contexto do usuário contendo informações de autorização
        permission: Permissão requerida no formato 'resource:action'
    
    Returns:
        bool: True se autorizado, False caso contrário
    """
    if not user_context:
        logger.warning(f"Tentativa de acesso sem contexto de usuário para permissão: {permission}")
        return False
    
    user_permissions = user_context.get("permissions", [])
    user_roles = user_context.get("roles", [])
    
    # Verificação direta de permissão
    if permission in user_permissions:
        return True
    
    # Verificação por roles (admin tem todas as permissões)
    if "admin" in user_roles:
        return True
    
    # Mapeamento de roles para permissões específicas
    role_permissions = {
        "llm_user": ["llm:create", "adapter:create"],
        "developer": ["llm:create", "adapter:create", "debug:access"],
    }
    
    for role in user_roles:
        if role in role_permissions and permission in role_permissions[role]:
            return True
    
    logger.warning(f"Acesso negado para usuário {user_context.get('user_id')} - permissão: {permission}")
    return False