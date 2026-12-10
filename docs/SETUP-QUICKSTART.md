# One-time GitHub setup (needed for real PRs)

The connected GitHub app can work with an accessible repository, but **cannot create repositories** in the current ChatGPT session. There is currently no visible repo for this AIO.

1. Create a **private, empty** GitHub repository, suggested name `the1darkj-whoop-aio` (do not auto-initialise with README).
2. Download `the1darkj-aio-agent-starter.git.bundle` from this chat and clone it locally:

   ```bash
   git clone the1darkj-aio-agent-starter.git.bundle the1darkj-whoop-aio
   cd the1darkj-whoop-aio
   git checkout main
   ./scripts/bootstrap_github.sh YOUR-OWNER/the1darkj-whoop-aio
   ```

   `bootstrap_github.sh` checks that your target GitHub repo is PRIVATE, pushes `main` and `integration`, and seeds 5 scoped workstream issues. It never merges a PR.
3. Ensure the GitHub connector has access to that repository (GitHub app installation permissions may need updating).
4. In repository Settings > Branches/Rulesets, protect **main** (require you as reviewer, required checks, no bypass/automerge), and protect `integration` (require tests/review). Admin approval is required; no connector call in this run changes branch protection.
5. Give a coding-agent runtime (Codex, GitHub Copilot coding agent if enabled, or another trusted worker) read/write access to the private repo, restricted to feature branches. Assign the five issues to agents, or let the separate ChatGPT task worker tackle them after the GitHub connector can see this repo.
6. The integrator reviews workstream PRs into `integration`. Only you can merge the final PR into `main`. `scripts/release_gate.py --phase production` remains fail-closed until objective electrical/firmware/physical evidence is supplied.

**Security:** Never give a worker a personal access token in issue text or chat. Use least-privilege app credentials. Do not permit agent-driven orders or blind merge.
