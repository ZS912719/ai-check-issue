---
date: 2026-12-10
task: Advance milestone v0.4.0 Issues #9 through #16 in github-issue-acceptance
status: completed
model: Gemini 4 Neon (High)
issue: "#9, #10, #11, #12, #13, #14, #15, #16"
commit: ef8331f, adb949e, e75f7b8, c977c61, dd01652, c1cdc77, aa0e79a, 0715579
context_files:
  - skills/github-issue-acceptance/SKILL.md
  - skills/github-issue-acceptance/agents/openai.yaml
  - skills/github-issue-acceptance/assets/review-report.md
  - skills/github-issue-acceptance/references/issue-contract.md
  - skills/github-issue-acceptance/references/workflow-design.md
  - skills/github-issue-acceptance/references/verification.md
  - .github/workflows/issue-acceptance-reusable.yml
  - engine/issue_acceptance/cli.py
  - engine/issue_acceptance/config.py
  - engine/issue_acceptance/github_api.py
  - engine/issue_acceptance/guardrails.py
  - engine/issue_acceptance/parser.py
  - engine/issue_acceptance/provider.py
  - engine/issue_acceptance/sanitizer.py
  - engine/issue_acceptance/test_runner.py
  - tests/test_reusable_engine.py
  - dist/github-issue-acceptance.zip
  - dist/github-issue-acceptance.zip.sha256
  - README.md
  - AI_LOG.md
---

## Reproducible Prompt

Advance all eight open Issues (`#9` through `#16`) in milestone `v0.4.0` of `ZS912719/ai-check-issue` sequentially on `main` using single-responsibility Conventional Commits. Do not create or push a `v0.4.0` Git tag or publish a GitHub Release, and leave all Issues open for human maintainer review and closure:

1. **Issue `#9` (`feat(provider)`)**: Default unspecified model selection to `deepseek`/`deepseek-flash` (`https://api.deepseek.com/chat/completions`, `DEEPSEEK_API_KEY`, Thinking Mode enabled, `max_output_tokens: 8192`) while allowing explicit overrides and continuing to require explicit user confirmation for budget ceilings and automatic closure policies; require pre-deployment API Model ID verification, safe stripping of outer ```` ```json ... ``` ```` fences, redacted HTTP 4xx/5xx diagnostics, and `finish_reason`/`completion_tokens` logging on malformed JSON.
2. **Issue `#10` (`fix(actions)`)**: Standardize read-only `GITHUB_TOKEN` HTTP 403 collaborator fallback (`author_association` `OWNER`/`MEMBER`/`COLLABORATOR` + `workflow_dispatch` on personal repos preserving `contents: read`, documenting multi-role org trade-offs and keeping `NONE`/`CONTRIBUTOR` and unverified bots blocked), treat empty/unset `vars.*` as fallback to `config.json`, accept `head.sha` or `merge_commit_sha` for merged PRs (`merged: true`), and recommend Node 24-compatible GitHub Actions majors.
3. **Issue `#11` (`fix(review)`)**: Scan full raw strings of every model-authored field for prohibited patterns and grounded citations prior to soft-clamping benign verbose prose (`800`/`500`/`300` chars), dropping the 2x hard rejection ceiling on clean verbose prose per maintainer decision while keeping all security/grounding violations fail-closed as `rejected_output`, and filter verified-publisher halted placeholder comments (`unavailable`, `rejected_output`, `budget_exhausted`, `stale`) out of model history while retaining valid prior evaluations.
4. **Issue `#12` (`feat(ux)`)**: Add a deterministic copy-ready non-self-authorizing `approve-acceptance: criteria_digest=<hex> test_plan_digest=<hex>` snippet to `assets/review-report.md` when approval is pending/invalidated, add curated onboarding presets (*Low-Budget Observation*, *Team Standard*, *Strict Public OSS*) without auto-selecting budget or closure silently, document metadata-only / `workflow_run` linked PR-push triggers (forbidding `pull_request_target` code checkout), and document maintainer endorsement for `silent_wait` external Issues.
5. **Issue `#13` (`fix(budget)`)**: Classify `non_billed` (`missing_secret`, `data_sharing_not_approved`, local redirect/endpoint blocks, HTTP `400`/`401`/`403`, `budget_exhausted`) vs. `potentially_billed` (HTTP `200` including `JSONDecodeError`/`rejected_output`, HTTP `429`/`5xx`, timeouts, cancellations, ambiguous/missing metadata) outcomes while keeping serialized daily UTC reservation fail-closed.
6. **Issue `#14` (`feat(distribution)`)**: Document SHA-pinned Reusable Workflow distribution alongside standalone fallback in `SKILL.md` and `references/workflow-design.md`, and implement `.github/workflows/issue-acceptance-reusable.yml`, pure-stdlib `engine/issue_acceptance/`, and offline `tests/test_reusable_engine.py`.
7. **Issue `#15` (`test(v0.4.0)`)**: Add behavioral and authoring self-check verification cases for `#9`–`#14` to `references/verification.md`, explicitly distinguishing what offline checks prove from what they do not prove.
8. **Issue `#16` (`chore(release)`)**: Bump `SKILL.md` `metadata.version` to `0.4.0`, update `agents/openai.yaml` (preserving the 25–64 character `short_description` limit), `README.md` (relative paths only, keeping published release links on `v0.2.0`), and `AI_LOG.md`, rebuild and verify the 10-file `dist/github-issue-acceptance.zip` archive and `.sha256`, run offline validation, push `main` to `origin/main`, sync the repository description, and post delivery comments on `#9`–`#16`.

## Key Actions

- Committed `#9` (`ef8331f`), `#10` (`adb949e`), `#11` (`e75f7b8`), `#12` (`c977c61`), `#13` (`dd01652`), `#14` (`c1cdc77`), `#15` (`aa0e79a`), and `#16` (`0715579`) sequentially on `main`.
- Implemented the pure-stdlib reusable workflow engine (`engine/issue_acceptance/`) and `.github/workflows/issue-acceptance-reusable.yml` with `cache-mode: none` propagation, Node 24-compatible actions, trusted default-branch `.github/issue-acceptance/test-registry.json` loading, Open-Milestone roadmap rules, and `billing_class` check-run annotation support.
- Added offline behavioral unit tests in `tests/test_reusable_engine.py` covering `#9`–`#14` and workflow static invariants.
- Rebuilt `dist/github-issue-acceptance.zip` (10 files) and `dist/github-issue-acceptance.zip.sha256` (`3855e133cb74606ece5f92d3944b9635cd659c8a57dea7207cd974562659893b`).

## Verified Outcomes

- **What offline validation proved:** `python -m unittest discover -s tests -v` passed all 7 unit tests in `tests/test_reusable_engine.py`, and `.local/verify-v0.4.0.py` passed all 13 checks using PyYAML 6.0.3 and skill-creator `quick_validate.py`: `SKILL.md` `metadata.version == "0.4.0"`, `agents/openai.yaml` `short_description` length 60 (`25 <= len <= 64`) and `$github-issue-acceptance` presence, YAML parsing across all skill documents and `.github/workflows/issue-acceptance-reusable.yml`, zero broken relative links, zero CJK characters, zero machine-specific absolute paths, and exact 10-file ZIP/SHA-256 parity.
- **What offline validation did not prove:** No live DeepSeek API calls or token billing were executed, no live GitHub Actions workflows or Branch Protection / Rulesets API mutations were run on any repository, and OS/container isolation beyond trusted test registries and `cache-mode: none` declarations was not tested on live runners.
