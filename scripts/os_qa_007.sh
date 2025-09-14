#!/bin/bash
set -e

# ==============================================================================
# OS-QA-007: Atualização das Configurações de Qualidade e Sincronização de Dependências
# ==============================================================================

echo "INFO: Iniciando OS-QA-007..."

has_cmd() { command -v "$1" >/dev/null 2>&1; }

echo "INFO: Fase 1 - Sincronizando dependências (poetry.lock)"
if has_cmd poetry; then
  set +e
  poetry lock --no-update
  RC=$?
  set -e
  if [ $RC -ne 0 ]; then
    echo "WARN: Falha ao regenerar lockfile (possível ambiente offline). Prossiga manualmente quando possível."
  else
    echo "INFO: poetry.lock regenerado com sucesso."
  fi
else
  echo "WARN: Poetry não encontrado. Pule a sincronização do lockfile."
fi

echo "INFO: Fase 2 - Rodando pre-commit (black, ruff, etc.)"
if has_cmd pre-commit; then
  pre-commit run --all-files || true
else
  echo "WARN: pre-commit não encontrado. Instale e rode manualmente: pre-commit run --all-files"
fi

echo "INFO: OS-QA-007 concluída. Faça commit das alterações, se houver."
