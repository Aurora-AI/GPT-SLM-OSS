# src/aurora_platform/services/auth_service.py
import json
import logging
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, Optional

from jose import JWTError, jwt
from passlib.context import CryptContext

from aurora_platform.core.config import settings

__all__ = [
    "verify_password",
    "get_password_hash",
    "create_access_token",
    "create_refresh_token",
    "verify_token",
    "authenticate_user",
]

# Configuração do contexto de criptografia
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

log = logging.getLogger(__name__)


def _load_users_from_env_or_file() -> Dict[str, Any]:
    """Carrega o dicionário de usuários a partir da variável de ambiente
    `AUTH_USERS_JSON` (string JSON) ou do arquivo apontado por `AUTH_USERS_FILE`.

    O formato esperado é um mapeamento de username -> {username, hashed_password, email}.
    Se nada estiver configurado, retorna um dicionário vazio.
    """
    # 1) Try env var (preferred for CI / secrets management)
    users_json = os.getenv("AUTH_USERS_JSON")
    if users_json:
        try:
            users = json.loads(users_json)
            if isinstance(users, dict):
                return users
            log.warning(
                "AUTH_USERS_JSON não está no formato esperado (dict). Ignorando.")
        except Exception as exc:  # pragma: no cover - error path
            log.warning("Falha ao parsear AUTH_USERS_JSON: %s", exc)

    # 2) Try file path from env or settings
    users_file = os.getenv("AUTH_USERS_FILE") or getattr(
        settings, "AUTH_USERS_FILE", None)
    if users_file:
        p = Path(users_file)
        if p.exists():
            try:
                return json.loads(p.read_text(encoding="utf-8"))
            except Exception as exc:  # pragma: no cover - error path
                log.warning(
                    "Falha ao ler/parsear AUTH_USERS_FILE '%s': %s", users_file, exc)

    # No users configured — explicit empty dict to avoid hardcoded secrets
    log.info(
        "Nenhum usuário configurado via AUTH_USERS_JSON/AUTH_USERS_FILE; "
        "autenticação baseada em usuários mock desabilitada."
    )
    return {}


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifica se a senha em texto plano corresponde ao hash."""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Gera o hash de uma senha."""
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Cria um token de acesso JWT."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(
        to_encode, settings.SECRET_KEY.get_secret_value(), algorithm=settings.ALGORITHM)
    return encoded_jwt


def create_refresh_token(data: dict) -> str:
    """Cria um refresh token JWT."""
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(
        to_encode, settings.SECRET_KEY.get_secret_value(), algorithm=settings.ALGORITHM)
    return encoded_jwt


def verify_token(token: str) -> Optional[dict]:
    """Verifica e decodifica um token JWT."""
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY.get_secret_value(),
            algorithms=[settings.ALGORITHM],
        )
        return payload
    except JWTError:
        return None


def authenticate_user(username: str, password: str):
    """Autentica um usuário verificando suas credenciais.

    Usuários devem ser fornecidos via variável de ambiente `AUTH_USERS_JSON`
    (recomendado) ou via arquivo apontado por `AUTH_USERS_FILE`.
    Cada usuário é um objeto com chaves: username, hashed_password, email.
    Retorna o objeto usuário em caso de sucesso, ou False caso contrário.
    """
    users_db = _load_users_from_env_or_file()
    if not users_db:
        # Para ambientes controlados, preferimos falhar a autenticar em vez de usar credenciais hardcoded
        return False

    user = users_db.get(username)
    if not user:
        return False
    hashed = user.get("hashed_password")
    if not hashed:
        return False
    if not verify_password(password, hashed):
        return False
    return user
