#!/usr/bin/env bash
set -euo pipefail

mkdir -p .git/hooks
cat > .git/hooks/pre-commit <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
# EXEMPLO_GUARD hook installation removed. EXEMPLO_GUARD checks are enforced in CI via
# `.github/workflows/exemplo-guard.yml`. If you need a local pre-commit check,
# re-enable it intentionally and document the reason in an issue.
echo "Note: EXEMPLO_GUARD pre-commit hook not installed. EXEMPLO_GUARD checks run in CI."
exit 0
EOF

chmod +x .git/hooks/pre-commit
echo "[hooks] pre-commit instalado."
