OS-AUDIT-COMPLIANCE-20250921-001 - Phase A Summary

Generated: 2025-09-21

Key findings (top-level)

1. Inconsistent build/dependency mechanism
   - Found multiple references (>=13) to "pip install -r requirements.txt" in Dockerfiles, CI workflows and init scripts.
   - Risk: production/CI images may diverge from Poetry-managed environments, undermining deterministic builds.

2. Fragmented project manifests
   - Root `pyproject.toml` and `poetry.lock` exist, but `elysian/aurora-core/pyproject.toml` and lock also exist.
   - Policy decision needed: single root-managed manifest vs per-component pyproject files.

3. Legacy import usage
   - At least 27 occurrences of legacy `src`-style imports remain across tests and patches.
   - Temporary proxy shims were added to stabilize tests; these are technical debt and must be removed after topology normalization.

4. Quality tooling is present but dispersed
   - Dev tools (black, ruff, flake8, mypy, pytest) are present in `poetry.lock` and some `.pre-commit-config.yaml` references exist in component patches.

Primary recommendations

- Immediately plan changes to Dockerfiles/build scripts to either:
  a) Use Poetry directly in image builds (preferred), or
  b) Generate `requirements.txt` from `poetry export -f requirements.txt --output requirements.txt` at build time so images remain deterministic.

- Approve pilot migration (Phase B) for `apps/aurora_toolbelt`.
  - Create `apps/aurora_toolbelt/pyproject.toml` (Poetry), add dev dependencies, run tests under `.venv_tests`.
  - Document the steps in a migration playbook.

- Create a short-term tech debt task to track and remove the proxy shims once all components import from the normalized package layout.

Artifacts produced

- `reports/OS-AUDIT-COMPLIANCE-20250921-001-inventory.json`
- `reports/OS-AUDIT-COMPLIANCE-20250921-001-summary.md`

Next actions (awaiting your approval)

- Proceed with Phase B (pilot migration of `aurora_toolbelt`).
- Or, if you prefer, I can first generate a `requirements.txt` compatibility export and update the top Dockerfiles to use it as a stopgap.

Please confirm which action I should take next.