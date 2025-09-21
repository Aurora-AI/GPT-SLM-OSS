#!/usr/bin/env bash
set -euo pipefail

# Requisitos: gh (autenticado), docker (opcional p/ actionlint)
# Uso:
#   export AZURE_CLIENT_ID=...
#   export AZURE_TENANT_ID=...
#   export AZURE_SUBSCRIPTION_ID=...
#   export GEMINI_API_KEY=...
#   bash scripts/setup_github_deploy_env.sh

need() { command -v "$1" >/dev/null 2>&1 || { echo "Falta: $1"; exit 1; }; }

need gh

REPO="$(gh repo view --json nameWithOwner -q .nameWithOwner)"
echo "Repo: $REPO"

# 1) Criar Environments (idempotente)
for ENV in production staging; do
  echo "Garantindo Environment: $ENV"
  gh api \
    --method PUT \
    "repos/$REPO/environments/$ENV" \
    --silent >/dev/null || true
done

# 2) Validar vars obrigatórias
req=(AZURE_CLIENT_ID AZURE_TENANT_ID AZURE_SUBSCRIPTION_ID GEMINI_API_KEY)
for v in "${req[@]}"; do
  [[ -n "${!v:-}" ]] || { echo "Erro: export $v=<valor>"; exit 1; }
done

# 3) Setar secrets no repo (poderiam ser por environment, mas repo-level já atende)
echo "Setando GitHub Secrets (repo level)…"
printf %s "$AZURE_CLIENT_ID"       | gh secret set AZURE_CLIENT_ID       --repo "$REPO" --body-
printf %s "$AZURE_TENANT_ID"       | gh secret set AZURE_TENANT_ID       --repo "$REPO" --body-
printf %s "$AZURE_SUBSCRIPTION_ID" | gh secret set AZURE_SUBSCRIPTION_ID --repo "$REPO" --body-
printf %s "$GEMINI_API_KEY"        | gh secret set GEMINI_API_KEY        --repo "$REPO" --body-

echo "Secrets configurados com sucesso."

# 4) Lint do workflow (opcional – precisa de Docker)
if command -v docker >/dev/null 2>&1; then
  echo "Rodando actionlint…"
  docker run --rm -v "$PWD":/repo -w /repo rhysd/actionlint:latest || true
else
  echo "Docker não encontrado; pulando actionlint."
fi

# 5) Smoke check (local) do Azure CLI (não interfere no GitHub Actions)
if command -v az >/dev/null 2>&1; then
  echo "az --version:"
  az --version | head -n 1 || true
fi

echo "OK. Environments + Secrets prontos."
echo "Dispare um teste: gh workflow run 'Deploy' -f target_environment=staging"
