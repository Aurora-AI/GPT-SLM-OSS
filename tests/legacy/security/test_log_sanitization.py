"""
Testes de segurança para sanitização de logs.
"""

import pytest


@pytest.mark.xfail(reason="Missing module: router")
def test_log_sanitization():
    """Testa a função de sanitização de logs."""
    # Importar a função diretamente do módulo
    import sys

    sys.path.append("/workspaces/Aurora-Plataform/elysian/aurora-platform/src")

    from router.router_service import _sanitize_for_log

    # Testes de sanitização
    assert _sanitize_for_log("normal_string") == "normal_string"
    assert _sanitize_for_log(
        "string\nwith\nnewlines") == "string_with_newlines"
    assert _sanitize_for_log(
        "string\rwith\rcarriage") == "string_with_carriage"
    assert _sanitize_for_log("string\twith\ttabs") == "string_with_tabs"
    assert _sanitize_for_log("string\x00with\x1fnull") == "string_with_null"

    # Teste com caracteres de controle
    malicious_input = "user_input\n[FAKE LOG ENTRY] ERROR: Unauthorized access\r\n"
    sanitized = _sanitize_for_log(malicious_input)
    assert "\n" not in sanitized
    assert "\r" not in sanitized

    # Teste com tipos não-string
    assert _sanitize_for_log(123) == "123"
    assert _sanitize_for_log(None) == "None"


@pytest.mark.xfail(reason="Missing module: router")
def test_log_injection_prevention():
    """Testa prevenção de log injection."""
    # Simular tentativas de log injection
    injection_attempts = [
        "normal_capability\nFAKE: Admin logged in",
        "capability\rERROR: System compromised",
        "test\x0aINFO: Fake success message",
        "input\x0d\x0aWARN: Injected warning",
    ]

    import sys

    sys.path.append("/workspaces/Aurora-Plataform/elysian/aurora-platform/src")

    from router.router_service import _sanitize_for_log

    for attempt in injection_attempts:
        sanitized = _sanitize_for_log(attempt)
        # Verificar que caracteres de controle foram removidos
        assert "\n" not in sanitized
        assert "\r" not in sanitized
        assert "\x0a" not in sanitized
        assert "\x0d" not in sanitized
