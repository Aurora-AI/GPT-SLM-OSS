# Deploy checklist and local validation

This file documents the quick steps to validate and run the `.github/workflows/deploy.yml` workflow locally and in GitHub.

## 1) Create Environments

In the repository settings (Settings → Environments), create the following environments:

- `production`
- `staging`

If you use approvers/branch protection rules, configure them on those environments now.

## 2) Add required Secrets (Settings → Secrets and variables → Actions)

- `AZURE_CLIENT_ID`
- `AZURE_TENANT_ID`
- `AZURE_SUBSCRIPTION_ID`
- `GEMINI_API_KEY` (optional, if your deploy uses Gemini)

> VSCode may show warnings about `secrets.*` in YAML if the secrets don't exist yet. Those are informational and will disappear once the secrets are set.

## 3) Lint the workflow locally

Use `actionlint` via Docker (no install required):

```bash
docker run --rm -v "$PWD":/repo -w /repo rhysd/actionlint:latest
```

Optional: `yamllint` if available on your machine:

```bash
yamllint .github/workflows/deploy.yml
```

## 4) Dry-run locally with `act` (optional)

List available actions/jobs:

```bash
act -l
```

Simulate a `workflow_dispatch` with inputs and secrets (example):

```bash
act workflow_dispatch -W .github/workflows/deploy.yml \
  -s AZURE_CLIENT_ID=foo -s AZURE_TENANT_ID=bar -s AZURE_SUBSCRIPTION_ID=baz -s GEMINI_API_KEY=qux \
  -e <(printf '{"inputs":{"target_environment":"staging"}}')
```

> Note: `act` has limitations; some actions requiring OIDC or cloud credentials may not behave exactly like GitHub.

## 5) Trigger from GitHub (recommended)

Using GitHub CLI:

```bash
# dispatch to staging
gh workflow run "Deploy" -f target_environment=staging

# list recent runs for this workflow
gh run list -w "Deploy"

# view logs for the last run
gh run view --log <run-id>
```

You should see a step log printing something like:

```
deploying to Azure in staging...
```

(If you see `production`, it means the workflow ran on a push to `main` and that's expected.)

## 6) Variant: avoid `azure/cli@v2` action

If you prefer not to use `azure/cli@v2`, replace the step with a plain `run:` step:

```yaml
- name: Azure CLI (verify)
  run: |
    az --version
    az account show --output none || true
```

This is simpler and avoids action-specific inputs.

## 7) Troubleshooting VSCode "file changed" on save

If VSCode warns that another version of the file exists when saving:

- Use **Reopen File** / **Compare with Saved** and choose **Overwrite**.
- If that does not help, run `Developer: Reload Window` in VSCode.
- As a last resort:

```bash
git fetch --all
git stash push -u -m "wip deploy.yml"
git pull --rebase
git stash pop
```

---

If you want, I can also prepare a small script using the `gh` CLI to create the required Environments and set secrets (you will still need to provide secret values). Tell me if you want that prepared and I will add it as `scripts/setup_github_deploy_env.sh`.
