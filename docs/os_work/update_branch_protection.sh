#!/usr/bin/env bash
# docs/os_work/update_branch_protection.sh
#
# Purpose: Generate `gh api` commands to update branch protection for
# Aurora-AI/Aurora-Plataform. This script is a *dry-run by default*.
# To actually apply changes pass --apply. The script produces the
# exact `gh api --method PUT` commands (or runs them) for review/audit.
#
# Targets: main, release/0.1.0, release/0.1.1
# Required status checks to enforce: lint, unit-tests, integration-tests
#
# Safety: By default this script only prints the commands it would run.
# If you run with --apply it will execute them using `gh api` and requires
# that you have authenticated `gh` with sufficient permissions.

set -euo pipefail

OWNER="Aurora-AI"
REPO="Aurora-Plataform"
DRY_RUN=1

targets=("main" "release/0.1.0" "release/0.1.1")
required_checks=("lint" "unit-tests" "integration-tests")

usage() {
  cat <<EOF
Usage: $0 [--apply] [--help]

Options:
  --apply   Actually run the gh api PUT calls (requires gh auth)
  --help    Show this help

Note: This script is intended to be reviewed and executed by repository
administrators. By default it prints the gh api commands (dry-run).
EOF
}

if [ "${1-}" = "--help" ]; then
  usage
  exit 0
fi

if [ "${1-}" = "--apply" ]; then
  DRY_RUN=0
fi

# Helper: build required_status_checks body in gh api -f/-F form
build_required_checks_args() {
  local -n checks=$1
  local args=()
  args+=("-f required_status_checks[strict]=true")
  for c in "${checks[@]}"; do
    args+=("-F required_status_checks[contexts][]=$c")
  done
  echo "${args[@]}"
}

# Helper: print or run command
run_or_echo() {
  if [ "$DRY_RUN" -eq 1 ]; then
    echo "+ DRY-RUN: $*"
  else
    echo "+ RUNNING: $*"
    eval "$*"
  fi
}

# Validate dependencies
if ! command -v gh >/dev/null 2>&1; then
  echo "ERROR: gh CLI not found. Install and authenticate gh before running --apply." >&2
  exit 2
fi

# Optionally require jq for introspection (not strictly required)
if ! command -v jq >/dev/null 2>&1; then
  echo "Warning: jq not found. The script will still generate gh api calls but cannot fetch current protection details." >&2
fi

# Build the arguments once
req_args=()
# We'll store them as a string; build_required_checks_args prints them
req_args_str=$(build_required_checks_args required_checks)

# For each target branch, we attempt to GET current protection to preserve
# some fields (like required_pull_request_reviews) when available.
# If jq is present we will attempt to extract existing required_pull_request_reviews and
# include them in the PUT body; otherwise we will omit that field (leaving it null).

for branch in "${targets[@]}"; do
  echo "\n--- BRANCH: $branch ---"
  echo "Preparing gh api PUT for /repos/$OWNER/$REPO/branches/$branch/protection"

  # Default base command
  # We'll construct a gh api command using -f and -F flags for portability.

  # Attempt to fetch existing protection to preserve reviews settings
  pr_reviews_args="-f required_pull_request_reviews=null"
  if command -v jq >/dev/null 2>&1; then
    set +e
    existing=$(gh api "/repos/$OWNER/$REPO/branches/$branch/protection" -H "Accept: application/vnd.github+json" 2>/dev/null)
    rc=$?
    set -e
    if [ $rc -eq 0 ] && [ -n "$existing" ]; then
      # Try to extract required_pull_request_reviews settings
      rpr=$(echo "$existing" | jq -r '.required_pull_request_reviews // empty') || true
      if [ -n "$rpr" ] && [ "$rpr" != "null" ]; then
        # We will include the field as-is by sending the whole object via -f
        # Since gh api -f doesn't accept nested JSON easily, we will instead
        # craft a JSON body file when applying.
        pr_reviews_args="--include-existing-pr-reviews"
      fi
    fi
  fi

  # Prepare the final command: prefer to produce a JSON payload file when --apply
  # to avoid escaping complexity. For dry-run we'll echo a short form of the gh command.

  if [ "$DRY_RUN" -eq 1 ]; then
    echo "DRY-RUN: gh api --method PUT -H 'Accept: application/vnd.github+json' \"
    echo "  /repos/$OWNER/$REPO/branches/$branch/protection \"
    echo "  $req_args_str \"
    echo "  -f enforce_admins=true \"
    if [ "$pr_reviews_args" = "--include-existing-pr-reviews" ]; then
      echo "  (preserve existing required_pull_request_reviews if present)"
    else
      echo "  -f required_pull_request_reviews=null"
    fi
    echo "  -f restrictions=null"
    echo
    echo "(To apply: run '$0 --apply')"

  else
    # Build a temporary JSON payload file merging fields. We keep it conservative:
    # enforce_admins=true, required_status_checks as requested, restrictions=null.
    payload=$(mktemp)
    cat >"$payload" <<JSON
{
  "enforce_admins": true,
  "required_status_checks": {
    "strict": true,
    "contexts": [
JSON
    # Add contexts
    for c in "${required_checks[@]}"; do
      echo "      \"$c\"," >>"$payload"
    done
    # Remove trailing comma, close contexts array
    # We will re-edit file to remove last comma
    perl -0777 -pe 's/,\n\s*\]/\n    ]/s' -i "$payload" || true
    cat >>"$payload" <<JSON
  },
  "restrictions": null
}
JSON
    echo "Created payload file: $payload"

    # If we preserved PR reviews earlier and jq is available, attempt to merge that
    if [ "$pr_reviews_args" = "--include-existing-pr-reviews" ] && command -v jq >/dev/null 2>&1; then
      echo "Attempting to preserve existing required_pull_request_reviews..."
      existing=$(gh api "/repos/$OWNER/$REPO/branches/$branch/protection" -H "Accept: application/vnd.github+json") || true
      if [ -n "$existing" ]; then
        rpr=$(echo "$existing" | jq '.required_pull_request_reviews') || true
        if [ -n "$rpr" ] && [ "$rpr" != "null" ]; then
          # Merge into payload
          tmp2=$(mktemp)
          jq --argjson rpr "$rpr" '. + {required_pull_request_reviews: $rpr}' "$payload" >"$tmp2" && mv "$tmp2" "$payload" || true
          echo "Merged existing required_pull_request_reviews into payload"
        fi
      fi
    fi

    cmd=(gh api --method PUT -H "Accept: application/vnd.github+json" "/repos/$OWNER/$REPO/branches/$branch/protection" --input "$payload")
    # Execute
    run_or_echo "${cmd[*]}"
    # remove payload
    rm -f "$payload"
  fi

done

echo "\nScript finished. Review output above."
