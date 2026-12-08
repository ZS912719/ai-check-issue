---
date: 2026-12-08
task: Define Issue review boundaries, duplicate closure, remediation guidance, and default provider data-sharing policy
status: completed
model: Gemini 4 Neon (High)
issue: none
commit: 10c79d5
context_files:
  - skills/github-issue-acceptance/SKILL.md
  - skills/github-issue-acceptance/agents/openai.yaml
  - skills/github-issue-acceptance/references/issue-contract.md
  - skills/github-issue-acceptance/references/workflow-design.md
  - skills/github-issue-acceptance/references/verification.md
  - skills/github-issue-acceptance/assets/review-report.md
  - skills/github-issue-acceptance/assets/review-request.md
  - README.md
  - AI_LOG.md
  - .gitignore
  - dist/github-issue-acceptance.zip
  - dist/github-issue-acceptance.zip.sha256
---

## Reproducible Prompt

Update the `github-issue-acceptance` skill package to version `0.2.0` with explicit Issue review boundaries:

1. Prescribe reviewing all Issues and non-bot follow-up comments in the target repository (covering commit-less Issue triage as well as commit/PR acceptance review), while gating paid model calls and test execution on authorized collaborators/maintainers (external contributors receive only a bounded non-paid notice or wait for maintainer confirmation).
2. Include Open+Closed duplicate detection (recording corpus pagination/truncation boundaries) and Issue-quality checks; when deterministic checks confirm a duplicate, post a follow-up comment with the canonical original Issue URL and close the Issue using GitHub's native `duplicate` state (`state_reason: "duplicate"`, no `duplicate` label required), keeping suspected duplicates open.
3. Verify related commits against acceptance criteria using Issue-authorized tests; when any criterion is unmet, post AC-bound remediation guidance referencing exact commit SHAs, file locations, unmet reasons, actionable fix directions, and required evidence.
4. Enforce explicit non-goals: never edit repository code, push commits, open/modify PRs, bypass Issue-authorized test plans, relax acceptance criteria, or exceed configured model/budget ceilings.
5. Default-approve sending repository code diffs, Issue bodies, and comment contents to the user-specified model provider (while strictly prohibiting secrets or unapproved endpoints).
6. Update `README.md` (keeping `v0.1.0` published release links while noting the `0.2.0` source-tree and `dist/` update), `AI_LOG.md`, `.gitignore`, and rebuild `dist/github-issue-acceptance.zip` and `dist/github-issue-acceptance.zip.sha256`.

## Key Actions

- Updated `skills/github-issue-acceptance/SKILL.md` (`metadata.version: "0.2.0"`) and `agents/openai.yaml` to encode the fixed all-Issues scope, collaborator/maintainer gating, default provider data sharing, duplicate closure rule, AC-bound remediation guidance, and explicit non-goals.
- Updated `references/issue-contract.md`, `references/workflow-design.md`, `references/verification.md`, `assets/review-report.md`, and `assets/review-request.md` with triage/duplicate contracts, read-only repository contents permissions, verification matrix cases, and report structure.
- Updated `README.md`, `AI_LOG.md`, and `.gitignore` (ignoring `PROJECT_PROGRESS.local.md` and `.specstory/history/`).
- Rebuilt `dist/github-issue-acceptance.zip` and `dist/github-issue-acceptance.zip.sha256`.

## Verified Outcomes

- Verified YAML frontmatter and YAML files, `metadata.version == "0.2.0"`, relative links, absence of CJK characters and machine-specific absolute paths in committed files, exact 9-file ZIP content equivalence, SHA-256 checksum match, and gitignore status for `PROJECT_PROGRESS.local.md`.
