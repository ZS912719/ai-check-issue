# Issue and follow-up contract

## Issue writing rules

One Issue owns one concrete responsibility. State the problem, observable goal, in-scope behavior and exclusions. Split independently deliverable work into linked Issues instead of silently expanding the original task. Record dependencies, accountable person and any worker/device assignment separately; assignment is not an execution grant or distributed lease.

Use stable acceptance IDs such as `AC-1`. Each criterion states its trigger, expected observation and required evidence. Preserve unresolved policy decisions. An implementation summary and green existing tests do not independently establish acceptance.

Every testing Issue and validation scenario must state both **what it proves** and **what it does not prove**. Separate mocked APIs, local fixture processes, real providers, hosted CI and physical devices/accounts. Two instances on one machine are not physical two-device evidence.

Include goal, scope/non-goals, numbered criteria, failure handling, dependencies, open decisions, delivery/PR links, exact base/head commits, optional task-used knowledge revision, authorized test plan and approval evidence. Use `../assets/acceptance-issue.yml`. GitHub converts form input to editable Markdown: form validation is not a permanent schema or authorization boundary. Validate the current body on every run.

## Test-plan authority

An Issue decides which tests may run. Trusted repository policy decides who may authorize its test plan. Both conditions must hold. An untrusted actor adding a command or writing `approved: true` cannot grant permission. Resolve the effective plan from a policy-recognized maintainer approval bound to the exact plan digest or a controlled Issue-edit workflow. If provenance cannot be verified, require approval bound to that digest.

Prefer structured test IDs and argv arrays. Never `eval` arbitrary Issue prose, shell blocks or model-generated commands. The trusted runner maps approved IDs to repository commands and verifies Issue authorization for each invocation. Candidate scripts, dependencies and installation hooks remain untrusted executable code even when a test ID is valid.

Example plan structure, not an authorization:

```yaml
schema_version: 1
tests:
  - id: regression-example
    acceptance_ids: [AC-1]
    argv: [python, -m, pytest, -q, tests/test_example.py]
    working_directory: .
    environment: linux-python
    setup_steps: []
    timeout_seconds: 300
    network: none
    secret_names: []
    paid_calls: false
    proves: The named regression is rejected for the specified fixture.
    does_not_prove: Live provider access or physical multi-device behavior.
    required: true
```

Environment identifiers resolve to trusted runner definitions. Record dependency installation, containers/services, resource limits and network/credential capabilities in the plan. Unspecified fields affecting security/cost are unresolved, not implicitly enabled. Explicit `tests: []` means no tests are authorized, not that tests passed. A required criterion without evidence remains unverified.

Do not pass provider credentials or a write-capable GitHub token to candidate code. If an explicitly required integration test needs a scoped credential, define a dedicated protected environment and narrow credential/budget policy; never reuse publisher/model secrets. Unsupported Windows, GUI, live-device or privileged scenarios must be reported as unavailable/unrun.

Plan edits invalidate old approval and in-flight reports. Preserve verified approving actor, plan digest and source revision in evidence, never secret values. Setup checks themselves need an explicitly approved setup Issue/fixture test plan.

## Implementation follow-up / review request

Use `../assets/review-request.md` in an authorized comment: repository, Issue, exact 40-character base/head SHA (or explicit PR resolved to recorded head SHA), prior finding IDs, change explanation and claimed evidence links. The collector independently verifies evidence rather than trusting self-reported counts.

Resolve the candidate from this request or the configured authoritative linked PR. Validate repository/allowed fork policy, object existence, allowed source ref and comparison relationship. Multiple conflicting requests, inaccessible or local-only commits and unexplained divergent bases yield `needs_clarification`. Branch names are conveniences resolved to immutable SHAs; ambiguous short SHAs do not satisfy the final contract.

A PR push alone does not emit an Issue-comment event. If automatic re-review on pushes is desired, explicitly add a PR-head trigger mapped to opted-in linked Issues, or require a new review-request comment. Preserve the chosen trigger scope.

## Review results and closure

Use stable finding IDs; do not renumber old findings. Reference locations against the reviewed SHA. Distinguish `pass`, `changes_requested`, `incomplete`, `needs_clarification`, `unavailable`, `budget_exhausted` and `stale`. A model verdict alone cannot authorize closure.

Include input snapshot identity, base/head and optional knowledge SHA, model/reviewer version, allowed tests and observed results, limitations, prior/new findings and Actions evidence links. Never claim every check passed when only a subset ran or an alternate environment succeeded. Record first failures and the exact scope/environment of reruns.

The publisher may close as `completed` only when user-configured auto-close is enabled, every criterion has sufficient evidence, all required permitted checks passed, no unresolved finding/decision remains and the input snapshot is still current. Otherwise post the honest result and leave open. Do not auto-reopen previously closed Issues without a separately configured policy.

Source: [GitHub Issue form syntax](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/syntax-for-issue-forms).
