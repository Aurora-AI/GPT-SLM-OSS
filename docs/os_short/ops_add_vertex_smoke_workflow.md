# ops/add-vertex-smoke-workflow

Rápida OS para adicionar o workflow `ci-vertex-smoke.yml` ao `main` e permitir executar o smoke job.

Passos (cole/execute no seu terminal Git local):

```bash
# 0) Sincronizar refs
git fetch origin

# 1) Criar branch a partir do main
git switch -c ops/add-vertex-smoke-workflow origin/main

# 2) Trazer o workflow daquela feature branch (apenas o arquivo)
git checkout feat/arc-001-consolidate-architecture -- .github/workflows/ci-vertex-smoke.yml

# 3) Commit e push
git add .github/workflows/ci-vertex-smoke.yml
git commit -m "ci(smoke): add Vertex smoke workflow (opt-in via RUN_SMOKE_TESTS)"
git push -u origin ops/add-vertex-smoke-workflow

# 4) Abrir PR contra main
gh pr create \
  --title "ci(smoke): add Vertex smoke workflow" \
  --body "Workflow opcional para smoke do Vertex. Executa apenas se RUN_SMOKE_TESTS=1 e secrets estiverem configurados." \
  --base main --head ops/add-vertex-smoke-workflow
```

Checklist para executar o smoke após merge:

- [ ] `gh variable set RUN_SMOKE_TESTS -b "1" --repo Aurora-AI/Aurora-Plataform`
- [ ] `gh secret set GCP_PROJECT_ID -b "<SEU_GCP_PROJECT_ID>" --repo Aurora-AI/Aurora-Plataform`
- [ ] `gh secret set GCP_LOCATION -b "us-central1" --repo Aurora-AI/Aurora-Plataform`
- [ ] `gh secret set GCP_SERVICE_ACCOUNT_JSON < ./key.json --repo Aurora-AI/Aurora-Plataform`

Disparo do workflow (após merge):

```bash
gh workflow run ci-vertex-smoke.yml -r main --repo Aurora-AI/Aurora-Plataform
gh run list --workflow ci-vertex-smoke.yml --repo Aurora-AI/Aurora-Plataform
gh run watch <run-id> --repo Aurora-AI/Aurora-Plataform --exit-status
```
