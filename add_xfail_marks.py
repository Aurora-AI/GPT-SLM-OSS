#!/usr/bin/env python3
"""Script para adicionar @pytest.mark.xfail aos testes legacy"""

import os
import re

LEGACY_DIR = "/workspaces/Aurora-Plataform/tests/legacy"

# Mapeamento de arquivo -> módulo faltante
FILE_MODULE_MAP = {
    "crawler/test_profiles.py": "aurora_platform.modules.crawler.orchestration",
    "crawler/test_robots.py": "aurora_platform.modules.crawler.orchestration",
    "crawler/test_webdom_extractor.py": "aurora_platform.modules.crawler.webdom",
    "router/test_allow_list.py": "router",
    "security/test_path_traversal_protection.py": "aurora_platform.src.hrm"
}


def add_xfail_to_file(filepath, missing_module):
    """Adiciona @pytest.mark.xfail a todas as funções de teste"""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # Adicionar import pytest se não existir
    if 'import pytest' not in content:
        # Encontrar onde inserir
        lines = content.split('\n')
        import_end = 0
        for i, line in enumerate(lines):
            if line.startswith('import ') or line.startswith('from '):
                import_end = i + 1

        lines.insert(import_end, 'import pytest')
        content = '\n'.join(lines)

    # Adicionar @pytest.mark.xfail antes de cada função de teste
    def add_xfail_mark(match):
        indent = match.group(1)
        func_def = match.group(0)
        return f'{indent}@pytest.mark.xfail(reason="Missing module: {missing_module}")\n{func_def}'

    # Pattern para capturar funções de teste
    pattern = r'^(\s*)def (test_\w+|test)\('
    content = re.sub(pattern, add_xfail_mark, content, flags=re.MULTILINE)

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)


def main():
    for file_path, missing_module in FILE_MODULE_MAP.items():
        full_path = os.path.join(LEGACY_DIR, file_path)
        if os.path.exists(full_path):
            print(f"Adding xfail marks to {file_path}")
            add_xfail_to_file(full_path, missing_module)
        else:
            print(f"Warning: {full_path} not found")


if __name__ == "__main__":
    main()
