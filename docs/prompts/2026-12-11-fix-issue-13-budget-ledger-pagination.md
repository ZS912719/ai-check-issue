---
date: 2026-12-11
task: Fix Issue #13 (F-040-001) incomplete daily budget ledger pagination and fail-closed admission
status: completed
model: Gemini 4 Neon (High)
issue: "#13"
commit: 8fbcee3
context_files:
  - engine/issue_acceptance/github_api.py
  - engine/issue_acceptance/cli.py
  - tests/test_reusable_engine.py
  - docs/audits/2026-12-11-v0.4.0-acceptance.md
---

## Reproducible Prompt

Check and fix Issue `#13` (`F-040-001`) in `ZS912719/ai-check-issue` on `main`:

1. Commit the existing local acceptance audit records (`docs/audits/2026-12-11-v0.4.0-acceptance.md` and `AI_LOG.md`) as a separate atomic commit (`docs(audit): record initial v0.4.0 acceptance findings`).
2. Fix `engine/issue_acceptance/github_api.py` and `engine/issue_acceptance/cli.py` so the daily UTC budget ledger:
   - Paginates workflow runs (`per_page=100`, `max_pages=10`), run jobs (`per_page=100`, `max_pages=10`), and check-run annotations (`per_page=50`, `max_pages=5`).
   - Validates response structure and `total_count` completeness across pages, deduplicating by item ID and raising `BudgetLedgerError` on truncation, `total_count` mismatch, malformed responses, or page-limit exhaustion.
   - Fails closed in `run_review` on `(BudgetLedgerError, GitHubAPIError)` by returning `status="budget_exhausted"`, `verdict="budget_exhausted"`, `billing_class="non_billed"`, `calls_made=0`, and zero provider invocations.
3. Add offline regression tests in `tests/test_reusable_engine.py` covering paid reviews on page 2 of workflow runs (>100 runs) and page 2 of run jobs (>20 jobs), truncated run/job listings, API errors, and paginated check-run annotations.
4. Keep `skills/github-issue-acceptance/` and `dist/` unchanged, keep Issue `#13` open for human re-acceptance, run offline checks only (no paid calls, no live deployment, no tag/Release), push `main` to `origin/main`, and post an English remediation comment on `#13`.

## Key Actions

- Committed initial acceptance audit records in `7c3fed6`.
- Added `BudgetLedgerError`, `_paginate_counted_collection`, `_fetch_all_workflow_runs_for_day`, `_fetch_all_jobs_for_run`, and paginated `_is_confirmed_non_billed_job` in `engine/issue_acceptance/github_api.py`, and caught `(BudgetLedgerError, GitHubAPIError)` fail-closed as `budget_exhausted` (`billing_class="non_billed"`, `calls_made=0`) in `engine/issue_acceptance/cli.py` (`8fbcee3`).
- Added five offline F-040-001 regression tests in `tests/test_reusable_engine.py`.

## Verified Outcomes

- **What offline validation proved:** `python -m unittest discover -s tests -v` passed all 12 unit tests (7 existing + 5 new F-040-001 regressions), verifying with `urllib.parse.parse_qs` that page 2 is queried for >100 runs, >20 jobs, and >50 annotations, and that truncated listings or API errors fail closed with `budget_exhausted`, `billing_class="non_billed"`, and zero mocked provider calls. `.local/verify-v0.4.0.py` passed all 13 checks (PyYAML 6.0.3, `quick_validate.py`, ZIP/SHA-256 parity, relative links, English-only, and zero machine-specific paths).
- **What offline validation did not prove:** No live GitHub Actions workflow-run, job, or check-run annotation API pagination was executed, and no live DeepSeek provider billing or live workflow deployment was tested.
