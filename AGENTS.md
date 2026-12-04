# AGENTS.md

Rules for every human and AI agent working in `527lab/ecobite`.
This repository follows the **issue-driven-dev** workflow: every change starts from a GitHub issue and lands through a reviewed pull request.

## Language

- All user-facing UI text is **Traditional Chinese (繁體中文)**. Code identifiers, commit messages and API field names are English.
- Docs for the team (README, SPEC) are Traditional Chinese.

## Roles

| Role | Agent | Responsibilities | Must NOT |
|------|-------|------------------|----------|
| Orchestrator | **Grok Bot** | Writes and triages issues, assigns work, tracks status, decides when a PR is ready to merge. | Write feature code on behalf of the developer; bypass review. |
| Developer | **Claude Code** | Implements one issue per branch, writes tests, runs the local checks, opens the PR with `Closes #N`, addresses review findings. | Push to `main`, force-push, merge PRs, approve its own PR. |
| Reviewer | **agy** | Reviews PRs and reports findings as Blocker / Major / Minor / Nit against a specific head commit. | Push commits to the PR branch; merge. |

## Workflow

1. Work starts from an open issue `#N`.
2. Branch from an up-to-date `main`: `wf/<N>` (the workflow dispatcher creates the worktree).
3. If a dependency issue is not merged yet, merge `origin/main` first and build on what exists (see the TASK).
4. Commit messages reference the issue (`#N`).
5. Run the local checks before pushing (see Tooling). Nothing is pushed red.
6. Open a PR whose description contains `Closes #N`.
7. A PR is mergeable only when CI is green on its current head commit and the reviewer reports **0 Blocker / 0 Major**; the merge is pinned with `--match-head-commit <sha>`.

## Hard rules

- **Never push directly to `main`.** All changes go through PRs.
- **Never force-push** (`--force`, `--force-with-lease`) to any shared branch.
- **Never merge** a PR as the developer or reviewer agent.
- **Never commit secrets**: API keys, tokens, passwords, private keys, `.env*` files (only `.env.example` with placeholders).
- **Never commit generated output** (screenshots, `dist/`, `*.zip`, local databases).
- **Never commit real personal data.** Seed data is synthetic (fake stores, fake accounts).
- **Never skip hooks** or disable CI checks to get a PR green.
- Never oversell: stock decrement must stay a single atomic conditional UPDATE (see docs/SPEC.md).
- Keep the API contract in `docs/API.md` authoritative. If you must change it, change the doc in the same PR and say so in the PR description.
- Avoid unnecessary dependencies; any new runtime dependency must be justified in the PR.

## Tooling

- Backend (`backend/`): Python >= 3.11, `pytest`, `ruff`. From `backend/`: `pip install -r requirements-dev.txt && ruff check . && pytest`.
- Frontend (`frontend/`): Node >= 20, Vite. From `frontend/`: `npm ci && npm run lint && npm run build` (and `npm test` once tests exist).
- CI: `.github/workflows/ci.yml` runs backend (ruff + pytest) and frontend (lint + build) on pull requests and pushes to `main`.
