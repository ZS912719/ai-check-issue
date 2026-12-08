---
date: 2026-12-08
task: Remove auto duplicate closure and close five residual prompt-injection risks in the 0.2.0 skill package
status: completed
model: Gemini 4 Neon (High)
issue: none
commit: 433a2a5
context_files:
  - skills/github-issue-acceptance/SKILL.md
  - skills/github-issue-acceptance/agents/openai.yaml
  - skills/github-issue-acceptance/references/issue-contract.md
  - skills/github-issue-acceptance/references/workflow-design.md
  - skills/github-issue-acceptance/references/verification.md
  - skills/github-issue-acceptance/assets/review-report.md
  - README.md
  - AI_LOG.md
  - dist/github-issue-acceptance.zip
  - dist/github-issue-acceptance.zip.sha256
---

## Reproducible Prompt

Harden the `github-issue-acceptance` skill package (retaining metadata version `0.2.0`) to address the five residual prompt-injection risks identified in the security audit:

1. Remove automatic `duplicate` closure completely: verify cited canonical same-repository Issue URL(s), post a follow-up comment with the original Issue URL(s), and always leave duplicate Issues open for human confirmation and closure.
2. Strengthen deterministic publisher guardrails and template escaping: enforce tight per-field character limits and grounded packet citations (`AC-*`, verified SHA, verified repo path), flatten/escape newlines, pipes (`|`), Markdown headings, and code fences in table cells, and fail closed (`rejected_output`) on raw HTML, Markdown image exfiltration (`![...](...)`), reference-style/autolink/unverified external URLs, forged bot markers, arbitrary/mass `@mentions`, line-leading bot slash commands (`/merge`, `/approve`, `/deploy`), and GitHub closing keywords (`Closes/Fixes/Resolves #N`, cross-repo `#N`).
3. Guard `out_of_scope` silent skipping: allow silent skipping on GitHub only when deterministic checks confirm no linked commits/PRs, structured `AC-*` criteria, or test-plan/delivery references exist; downgrade `out_of_scope` classifications on artifact-bearing Issues to fail-closed `rejected_output`.
4. Mandate per-run randomized nonce delimiters (or provider-native structured separation) with collision/control-marker sanitization across all untrusted fields (target Issue, comments, Open+Closed history, PR descriptions, commit messages, diffs, and test logs).
5. Mandate that external-contributor bounded non-paid notices are purely static and never echo untrusted Issue titles, bodies, or comments.
6. Update `README.md`, `AI_LOG.md`, and rebuild `dist/github-issue-acceptance.zip` and `dist/github-issue-acceptance.zip.sha256`.

## Key Actions

- Updated `skills/github-issue-acceptance/SKILL.md`, `agents/openai.yaml`, `references/issue-contract.md`, `references/workflow-design.md`, `references/verification.md`, and `assets/review-report.md` to remove automatic `duplicate` closure and incorporate all five residual prompt-injection defenses.
- Synced `README.md` (preserving `v0.1.0` Release links while keeping source-tree version `0.2.0`) and `AI_LOG.md`.
- Rebuilt `dist/github-issue-acceptance.zip` and `dist/github-issue-acceptance.zip.sha256`.

## Verified Outcomes

- Verified YAML syntax, `metadata.version == "0.2.0"`, relative links, absence of CJK characters and machine-specific absolute paths in committed files, absence of stale automatic duplicate-closure claims, exact 9-file ZIP content equivalence, SHA-256 checksum match, and gitignore status for `PROJECT_PROGRESS.local.md`.
