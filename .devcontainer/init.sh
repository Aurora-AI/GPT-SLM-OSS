#!/usr/bin/env bash
set -euo pipefail

echo "[init] Iniciando setup do ambiente Aurora-Plataform..."

if [[ -f "pyproject.toml" ]]; then
  echo "[init] Detected pyproject.toml → instalando Poetry"
  pipx install poetry || true
  poetry config virtualenvs.in-project true
  poetry install --no-interaction --no-ansi
fi

if [[ -f "requirements.txt" ]]; then
  echo "[init] Detected requirements.txt → attempting poetry export fallback"
  if command -v poetry >/dev/null 2>&1 && [ -f pyproject.toml ]; then
    poetry export -f requirements.txt --without-hashes --output /tmp/requirements.txt || true
    python -m pip install -r /tmp/requirements.txt || python -m pip install -r requirements.txt
  else
    python -m pip install -r requirements.txt
  fi
fi

python --version
pip --version
echo "[init] Ambiente pronto."
