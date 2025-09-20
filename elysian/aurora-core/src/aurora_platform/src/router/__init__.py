"""
Shim/proxy para garantir a compatibilidade de importação com a estrutura legada
que pode tentar importar 'aurora_platform.src.router'.
"""

import importlib
import sys
from pathlib import Path

# Tenta importar o módulo 'src.router' diretamente.
# Isto funcionará se o PYTHONPATH estiver configurado corretamente (incluindo a raiz do projeto)
# e se os pacotes placeholder na raiz tiverem sido removidos/renomeados.
try:
    # Tenta importar o módulo 'src.router' que deve ser o caminho preferencial.
    importlib.import_module("src.router")
    # Se bem-sucedido, o Python agora conhece 'src' como um pacote de topo.
    # Importa explicitamente submódulos que os testes geralmente referenciam
    # e cria aliases no sys.modules para os nomes legados.
    try:
        importlib.import_module("src.router.router_service")
    except ImportError:
        # Não crítico — apenas tenta carregar o submódulo se disponível.
        pass

    # Mapeia o pacote pai e quaisquer submódulos carregados para os nomes legados
    for name, mod in list(sys.modules.items()):
        if name == "src.router":
            sys.modules["aurora_platform.src.router"] = mod
        elif name.startswith("src.router."):
            legacy_name = "aurora_platform." + name
            sys.modules[legacy_name] = mod

except ImportError:
    # Se a importação direta falhar, recorre a uma carga manual como fallback.
    # Este bloco é uma salvaguarda para ambientes de CI ou locais onde o sys.path
    # pode não estar configurado de forma ideal.
    try:
        # Define o caminho explícito para a implementação real do router.
        # Isto pressupõe uma estrutura de diretórios conhecida.
        # O __file__ deste shim aponta para .../aurora-core/src/aurora_platform/src/router/__init__.py
        # Portanto, subimos 4 níveis para chegar a 'aurora-core/src'
        # e depois descemos para a implementação real.
        core_root = Path(__file__).parent.parent.parent.parent.parent
        implementation_path = core_root.parent / "aurora-platform" / "src" / "router"

        # Adiciona a implementação ao sys.path para torná-la importável.
        sys.path.insert(0, str(implementation_path.parent))

        # Importa os submódulos necessários.
        from router import router_service

        # Cria os aliases necessários no sys.modules para que outros scripts possam encontrá-los
        # usando os caminhos de importação esperados.
        sys.modules["aurora_platform.src.router"] = sys.modules["router"]
        sys.modules["aurora_platform.src.router.router_service"] = router_service

    except (ImportError, FileNotFoundError):
        # Se o fallback também falhar, levanta uma exceção clara para facilitar a depuração.
        raise ImportError("Falha ao carregar o shim do router: não foi possível encontrar a implementação.")
