"""
Testes de segurança para sistema de allow-list do AuroraRouter.
"""
import pytest
from unittest.mock import patch, mock_open

from aurora_platform.src.router.router_service import (
    _allowed_module,
    _dispatch_internal_python,
    load_registry,
)


class TestAllowList:
    """Testes para validação de allow-list de módulos."""

    def test_allowed_module_with_authorized_gem(self):
        """Testa que Gem autorizado no registry é permitido."""
        mock_registry = {
            "capabilities": [
                {
                    "id": "hrm.evaluate",
                    "entrypoint": {
                        "module": "src.hrm.engine",
                        "function": "evaluate"
                    }
                }
            ]
        }
        
        assert _allowed_module("src.hrm.engine", mock_registry) is True

    def test_allowed_module_with_unauthorized_gem(self):
        """Testa que Gem não autorizado é rejeitado."""
        mock_registry = {
            "capabilities": [
                {
                    "id": "hrm.evaluate",
                    "entrypoint": {
                        "module": "src.hrm.engine",
                        "function": "evaluate"
                    }
                }
            ]
        }
        
        assert _allowed_module("src.malicious.module", mock_registry) is False

    def test_allowed_module_with_invalid_prefix(self):
        """Testa que módulos sem prefixo 'src.' são rejeitados."""
        mock_registry = {"capabilities": []}
        
        assert _allowed_module("malicious.module", mock_registry) is False
        assert _allowed_module("", mock_registry) is False
        assert _allowed_module("hrm.engine", mock_registry) is False

    def test_allowed_module_with_path_traversal_attempt(self):
        """Testa que tentativas de path traversal são rejeitadas."""
        mock_registry = {"capabilities": []}
        
        assert _allowed_module("src../malicious", mock_registry) is False
        assert _allowed_module("src.module..evil", mock_registry) is False

    def test_allowed_module_with_empty_registry(self):
        """Testa comportamento com registry vazio ou malformado."""
        assert _allowed_module("src.any.module", {}) is False
        assert _allowed_module("src.any.module", {"capabilities": []}) is False
        assert _allowed_module("src.any.module", None) is False

    @pytest.mark.asyncio
    async def test_dispatch_internal_python_authorized(self):
        """Testa execução autorizada de módulo."""
        with patch('aurora_platform.src.router.router_service.load_registry') as mock_load:
            mock_load.return_value = {
                "capabilities": [
                    {
                        "id": "test.capability",
                        "entrypoint": {
                            "module": "src.test.module",
                            "function": "test_function"
                        }
                    }
                ]
            }
            
            with patch('importlib.import_module') as mock_import:
                mock_module = type('MockModule', (), {'test_function': lambda **kwargs: "success"})()
                mock_import.return_value = mock_module
                
                result = await _dispatch_internal_python("src.test.module", "test_function", {})
                assert result == "success"

    @pytest.mark.asyncio
    async def test_dispatch_internal_python_unauthorized(self):
        """Testa que módulo não autorizado levanta exceção de segurança."""
        with patch('aurora_platform.src.router.router_service.load_registry') as mock_load:
            mock_load.return_value = {"capabilities": []}
            
            with pytest.raises(Exception) as exc_info:
                await _dispatch_internal_python("src.malicious.module", "evil_function", {})
            
            assert "não é permitido" in str(exc_info.value)

    def test_load_registry_file_handling(self):
        """Testa carregamento seguro do registry."""
        mock_yaml_content = """
version: 2
capabilities:
  - id: test.gem
    entrypoint:
      module: src.test.gem
      function: execute
"""
        
        with patch("builtins.open", mock_open(read_data=mock_yaml_content)):
            with patch("pathlib.Path.read_text") as mock_read:
                mock_read.return_value = mock_yaml_content
                registry = load_registry()
                
                assert registry["version"] == 2
                assert len(registry["capabilities"]) == 1
                assert registry["capabilities"][0]["id"] == "test.gem"