---
date: 2026-12-08
task: Resolve open security specification Issues #1, #2, and #3 in the github-issue-acceptance skill package
status: completed
model: Gemini 4 Neon (High)
issue: "#1, #2, #3"
commit: 5c9b55c, 30cc33b, 70f0b9d, 788e83d
context_files:
  - skills/github-issue-acceptance/SKILL.md
  - skills/github-issue-acceptance/references/issue-contract.md
  - skills/github-issue-acceptance/references/workflow-design.md
  - skills/github-issue-acceptance/references/verification.md
  - skills/github-issue-acceptance/assets/acceptance-issue.yml
  - skills/github-issue-acceptance/assets/review-request.md
  - skills/github-issue-acceptance/assets/review-report.md
  - dist/github-issue-acceptance.zip
  - dist/github-issue-acceptance.zip.sha256
  - README.md
  - AI_LOG.md
---

## Reproducible Prompt

Inspect open Issues `#1`, `#2`, and `#3` in `ZS912719/ai-check-issue`, define explicit execution and security boundaries, resolve each Issue sequentially in single-responsibility Conventional Commits while retaining skill `metadata.version: "0.2.0"` (no new Git tag or Release), rebuild `dist/github-issue-acceptance.zip` and its SHA-256 checksum, update documentation/logs, push commits to `origin/main`, and post explicit boundary and fix-delivery follow-up comments on Issues `#1`, `#2`, and `#3` without closing any Issue:

1. **Issue #1 (`security: bind automatic closure approval to acceptance criteria`)**: Require verified maintainer approval bound to both `criteria_digest` and `test_plan_digest` before automatic `completed` closure; invalidate prior closure approval and in-flight closure eligibility on criteria edits even when the test plan is unchanged while continuing permitted triage and reporting; reject ordinary authorized comments, self-written approval text, or model verdicts as substitutes.
2. **Issue #2 (`security: require verified bot identity before trusting review markers`)**: Require verified configured review publisher App/bot identity from trusted GitHub identity metadata together with `<!-- issue-acceptance-review:... -->` markers before loop suppression, prior-report recognition, deduplication, task-fingerprint exclusion, or summary-mode updates, while preserving explicitly authorized implementation-bot triggers.
3. **Issue #3 (`security: define cache isolation for untrusted candidate test jobs`)**: Prohibit candidate execution from writing shared GitHub Actions caches restored by trusted/privileged workflows using platform cache-access controls (`cache-mode: none` default) across normal events, `workflow_dispatch` manual recovery, reusable `workflow_call` workflows, and reused `setup-*` actions' automatic caching, failing closed or requiring an isolated alternative where platform cache controls are unsupported.

## Key Actions

- Fixed Issue `#1` in commit `5c9b55c` across `SKILL.md`, `references/issue-contract.md`, `references/workflow-design.md`, `references/verification.md`, `assets/acceptance-issue.yml`, `assets/review-request.md`, and `assets/review-report.md`.
- Fixed Issue `#2` in commit `30cc33b` across `SKILL.md`, `references/issue-contract.md`, `references/workflow-design.md`, `references/verification.md`, and `assets/review-report.md`.
- Fixed Issue `#3` in commit `70f0b9d` across `SKILL.md`, `references/issue-contract.md`, `references/workflow-design.md`, and `references/verification.md` after confirming GitHub Actions `cache-mode` and low-trust trigger documentation.
- Rebuilt `dist/github-issue-acceptance.zip` and `dist/github-issue-acceptance.zip.sha256` in commit `788e83d`.
- Updated `README.md`, `AI_LOG.md`, and this prompt record, and updated gitignored `PROJECT_PROGRESS.local.md` in Chinese.

## Verified Outcomes

- Verified YAML syntax (`SKILL.md` frontmatter, `agents/openai.yaml`, `assets/acceptance-issue.yml`), `metadata.version == "0.2.0"`, relative Markdown links, absence of CJK characters and machine-specific absolute paths in committed files, exact 9-file ZIP equivalence, and SHA-256 checksum match (`35be851f115216f15ebb45fc66aad727e1cafb2e494889b80a4b47dfb5020473`).
- Executed no paid model calls, candidate code runs, or remote smoke tests (`tests: []` boundary respected); posted explicit boundary and delivery follow-up comments on Issues `#1`, `#2`, and `#3` while keeping all three Issues open for human review and closure.
