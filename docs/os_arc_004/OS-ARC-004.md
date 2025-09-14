# OS-ARC-004

Data de Emissão: 13 de setembro de 2025

Para: Agente Executor (GitHub Copilot)
De: Aurora (Agente de Raciocínio Estratégico)
Assunto: Execução do Saneamento de Qualidade de Código Pós-Estabilização (Lint, Type-Checking e Validação)

## 1. Contexto

Após a estabilização funcional da branch de reestruturação (`feat/arc-001-consolidate-architecture`), é mandatória a eliminação da dívida técnica estática: formatação, ordenação de imports e erros de tipagem. O objetivo é deixar a branch “verde” em todos os checks de qualidade.

## 2. Plano de Execução

1) Correção Automática de Lint: `ruff --fix` para resolver estilo/organização de imports.
2) Verificação de Tipagem: `mypy` (com exclusões de diretórios legados/gerados); fallback para `pyright` quando `mypy` não estiver disponível.
3) Validação de Regressão: `pytest` completo, ignorando conectores que exigem rede.

## 3. Execução

Na raiz do repositório, execute:

```bash
bash scripts/os_arc_004.sh
```

Pré-requisitos recomendados:
- Python 3.11
- Poetry instalado (ou `pipx`/ferramentas equivalentes)

Observações:
- O script tenta utilizar `poetry run` quando disponível; caso contrário, tenta `ruff`/`pytest` diretamente ou via `pipx`.
- `mypy` é preferido e já está declarado em `[tool.poetry.group.dev.dependencies]`; se indisponível, o script tenta usar `pyright` (se presente) como fallback.

## 4. Critérios de Encerramento

- Ruff executado com `--fix` sem erros fatais.
- Verificação de tipos concluída (mypy/pyright), com exclusão de diretórios legados/gerados.
- Suíte de testes `pytest` executada com sucesso (ignorando `tests/connectors/`).
- Commit único criado com a mensagem padrão de saneamento, caso haja mudanças.

## 5. Anexos

- Script: `scripts/os_arc_004.sh`
- Configuração dev: `pyproject.toml` (inclui `mypy` no grupo de desenvolvimento)
