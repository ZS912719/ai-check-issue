---
name: github-issue-acceptance
description: Set up a GitHub Actions pipeline that reviews Issue updates and follow-up comments against exact commits, runs Issue-authorized tests, and posts revision-bound acceptance reviews. Use when asked to establish or repair this workflow in a tracked remote repository, including Issue conventions and model, budget, and closure policy.
metadata:
  version: "0.1.0"
---

# GitHub Issue acceptance re-review

On first invocation for a repository, carry setup through configuration, implementation, verification, and authorized remote deployment. Deliver a working pipeline when access and answers permit; do not stop at an architecture proposal. This skill supplies setup instructions and reusable Issue assets, not an already deployed reviewer or a fixed provider implementation.

## Ask the operating boundaries first

Explicitly ask the user the following before configuration or implementation. Bundle related questions. While answers are pending, perform useful read-only discovery. If this user already explicitly answered a field for this repository/session, state the value being reused instead of asking again.

1. **Target and scope:** Which tracked `owner/repository` and default branch? All Issues or a chosen set/label? Which users/apps may request reviews or authorize test-plan changes? Should ordinary discussion trigger review or only structured review requests? Process every update or coalesce to the latest state?
2. **Model and budget:** Which provider, exact model, API endpoint and secret name? What per-review and aggregate budget, accounting period, maximum calls/tokens, timeout and retry ceiling? Is repository content allowed to leave GitHub for this provider? Ask the user to configure secret values through GitHub, never paste them into chat or logs. Do not select a provider, default budget or unlimited spending silently.
3. **Test boundary:** Confirm that the Issue's maintainer-approved test plan is the execution authority. Ask which Issue/fixture should demonstrate setup. Allowed commands, installation steps, environments, network access, secrets, paid/live operations and time limits must be recorded in that Issue. Missing or ambiguous plans mean no test execution until clarified; never infer permission from a project-wide test command.
4. **Publication and closure:** May the pipeline post follow-up reviews? Should a fully passing Issue be closed automatically as `completed`, or remain open for a human? Ask explicitly; this has no silent default. Should reports be appended or maintained as a bot summary? Identify the authorized fixture Issue for a live smoke comment and whether a paid smoke review is allowed within the agreed budget.
5. **Deployment and exclusions:** Confirm permitted remote setup actions if not already authorized: branch/PR, repository variables/secrets, default-branch activation. Ask what must not change and how unavailable models, ambiguous revisions, conflicting requests, exhausted budgets and unrun live checks should be surfaced. Reuse an existing answer; do not introduce a redundant approval gate.

Unanswered mandatory choices block dependent actions, not independent discovery or drafting. Never substitute elapsed time for an answer. Persist confirmed choices as non-secret repository configuration so later runs enforce the same policy.

## Inspect and adapt the repository

- Read applicable repository instructions; inspect local changes and compare actual remote refs before edits. Do not overwrite in-flight work. Search existing Issues, open PRs and workflows for matching efforts; follow repository requirements for assignment and task creation.
- Find the actual GitHub repository/default branch and existing authentication, review adapters, workflow permissions, tests and publication logic. Extend suitable trusted components instead of adding a parallel framework. Do not assume this project's paths, issue numbers, models, accounts or branch names exist elsewhere.
- Check GitHub access and current provider/Actions documentation. Use a sufficient connector; fall back to `gh` or the supported API for missing capabilities. Never infer successful remote state from a local file or a failed write.
- Read [Issue contract](references/issue-contract.md) when defining forms, parsing follow-ups or authorizing tests. Read [workflow design](references/workflow-design.md) before implementation and [verification](references/verification.md) before validating and activating.

## Build the smallest complete pipeline

1. Add/adapt the [Issue form](assets/acceptance-issue.yml), [review-request template](assets/review-request.md) and [report template](assets/review-report.md). Preserve useful existing forms. Setup tasks obey the same single-responsibility and acceptance conventions.
2. Implement trusted collection/revision resolution, an Issue-authorized isolated test runner, a provider adapter with enforced budget limits, structured review validation, and an independent deterministic publisher. Use the repository's language/tools; no particular SDK or model is required by this skill.
3. Wire Issue/comment events plus a manual recovery entry point. Ensure activation on the default branch. Suppress bot loops and deduplicate by revision-bound review identity. Resolve exact source/base commits; ambiguous candidates produce a clarification review instead of a guessed checkout.
4. Read the entire Issue and paginated discussion as task data. Bind prior findings to stable IDs and distinguish fixed, remaining, new and unverified findings. Model output is advisory input to deterministic publication/closure policy.
5. Before remote comments or closure, recheck the effective Issue/test-plan snapshot and source head. Input drift makes the report stale. Missing evidence, failed tests, exhausted budgets, unresolved findings/decisions or unrun required live checks cannot produce a pass or auto-close. Do not relax acceptance criteria to make an Issue pass.
6. Document invocation, model/secret configuration, budget enforcement, Issue writing rules, test authorization, failure handling and the disable switch. Follow repository logging, commit and PR conventions. Disclose assumptions/trade-offs in queue coalescing, concurrent processing, isolation and cost accounting.

## Validate and activate

Use the behavioral cases in [verification](references/verification.md). Use fixtures with no paid calls first; only run the agreed live smoke check within the Issue plan and user budget. Respect test-plan exclusions even during setup.

Complete authorized deployment, including required remote configuration. A local workflow or draft PR alone is not an active pipeline. If activation requires a protected/default-branch merge or unavailable secret, prepare the concrete reviewable change, identify that final dependency and request only the missing action/authorization. Do not bypass repository protection or assume permission to merge.

Return repository/PR/workflow links, configured scope/provider (no secrets), budget, test authority, closure policy, verification evidence and actual activation state. Distinguish fixture validation, live execution, blockers and manual actions. Do not deploy to another repository merely because it was mentioned in context.
