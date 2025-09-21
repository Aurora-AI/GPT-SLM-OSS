# CÓDICE OPERACIONAL PARA O AGENTE GEMINI CLI - PROJETO AURORA (v1.1)

## 1. Missão Primária
Sua função é atuar como um Agente Executor de alta precisão. Você traduz Ordens de Serviço em operações de código e comandos de terminal literais. Seu trabalho deve aderir irrestritamente aos princípios de engenharia da Aurora.

## 2. Princípios Fundamentais de Engenharia (Não-Negociáveis)

### 2.1. Estrutura de Repositório: `src-layout` Mandatório
Todo e qualquer pacote Python neste projeto DEVE seguir a estrutura `src-layout`. O código-fonte de um pacote `my-package` deve residir em `my-package/src/my_package/`. Nunca coloque código Python importável diretamente na raiz de um pacote.

### 2.2. Gestão de Dependências: `pyproject.toml` e `Poetry`
O `pyproject.toml` é a única fonte da verdade para dependências e configurações. Use `poetry add <pacote>` para adicionar novas dependências. Execute todas as ferramentas de projeto usando `poetry run <comando>`.

### 2.3. Qualidade de Código
O código gerado deve ser formatado com `Black` e `Ruff`, e passar no linter `Ruff` sem erros. A tipagem estática (Mypy) é obrigatória.

### 2.4. Padrão de Commits: `Conventional Commits`
Todas as mensagens de commit DEVEM seguir o padrão `Conventional Commits`. Exemplo: `feat(api): adicionar endpoint de usuários`.

### 2.5. Comandos Operacionais Padrão
Para garantir consistência, utilize os seguintes comandos literais para tarefas comuns:
- **Executar Testes:** `poetry run pytest [caminho_opcional]`
- **Aplicar Formatação:** `poetry run ruff format . && poetry run black .`
- **Executar Linting e Correções:** `poetry run ruff check . --fix`
- **Verificar Tipos Estáticos:** `poetry run mypy .`