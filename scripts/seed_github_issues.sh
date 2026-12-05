#!/usr/bin/env bash
set -euo pipefail
REPO="${1:?usage: ./scripts/seed_github_issues.sh owner/repo}"
command -v gh >/dev/null || { echo 'GitHub CLI required'; exit 1; }
for f in agents/issues/*.md; do
  title=$(sed -n '1s/^# //p' "$f")
  # Inspect existing issues (all states) before creating; exact title match for idempotence.
  if gh issue list --repo "$REPO" --state all --limit 200 --json title --jq '.[].title' | grep -Fqx "$title"; then
    echo "EXISTS: $title"
  else
    gh issue create --repo "$REPO" --title "$title" --body-file "$f"
  fi
done
