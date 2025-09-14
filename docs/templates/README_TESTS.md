# Estrutura Padrão de Testes (Pytest)

A estrutura de diretórios para testes em qualquer novo serviço ou biblioteca deve seguir o seguinte padrão:

/tests
|-- conftest.py        # Fixtures comuns (ex: cliente de banco de dados em memória, configurações)
|-- test_api_feature.py  # Testes de integração para um endpoint/feature específico
|-- test_module_unit.py  # Testes unitários para uma lógica de negócio específica
