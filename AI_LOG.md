# AI assistance log

## Skill publication

### Reproducible request

Publish the existing github-issue-acceptance skill to ZS912719/ai-check-issue. Include an installable source directory and a ZIP package. Set a repository description that directly explains what the skill enables. Add a README covering capabilities, Codex installation by prompt or command, invocation, and suggested installation in other harnesses. Write all published content and commit messages in English.

### Approach

Inspect the remote repository, existing license, Issues, and open PRs before editing. Preserve the existing MIT license. Package the complete skill under skills/github-issue-acceptance, translate the Codex display name into English, and include the license in the installable folder. Document user-selected model/budget and closure policy, Issue-authorized tests, revision-bound review, and actual deployment requirements. Use current official harness documentation for installation guidance.

### Results and validation scope

The source skill, README, templates, references, ZIP archive, and SHA-256 checksum form the publication. Packaging validation checks skill metadata, YAML, internal links, English-only text, archive content, and matching file hashes. Remote availability and a temporary-directory installation are checked separately at handoff.

This task publishes a reusable setup skill. It does not deploy an acceptance-review workflow to a target project, choose a provider or budget, call a paid model, or demonstrate live automatic Issue closure. Other-harness installation guidance is documented rather than claimed as end-to-end tested.
