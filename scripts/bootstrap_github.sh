#!/usr/bin/env bash
set -euo pipefail
# Run locally after creating a PRIVATE empty GitHub repository and authenticating gh.
# Example: ./scripts/bootstrap_github.sh owner/the1darkj-whoop-aio
REPO="${1:?usage: ./scripts/bootstrap_github.sh owner/repo}"
command -v gh >/dev/null || { echo 'GitHub CLI (gh) required'; exit 1; }
command -v git >/dev/null || { echo 'git required'; exit 1; }
git rev-parse --is-inside-work-tree >/dev/null
# This script never merges into main.
gh repo view "$REPO" --json isPrivate --jq '.isPrivate' | grep -qx true || { echo 'Refusing: target repo is not PRIVATE'; exit 2; }
if git remote get-url origin >/dev/null 2>&1; then git remote set-url origin "https://github.com/$REPO.git"; else git remote add origin "https://github.com/$REPO.git"; fi
git push -u origin main
if ! git show-ref --verify --quiet refs/heads/integration; then git branch integration main; fi
git push -u origin integration
printf '\nBootstrap complete. Configure branch protection for main and integration in GitHub settings.\n'
./scripts/seed_github_issues.sh "$REPO"
printf 'Agent issues are seeded; configure a coding-agent runtime and owner-only protection for main.\n'
