# Workflow design and deployment

## Events

Listen to **all** `issues` activity (opened/edited/reopened) and **all** non-bot `issue_comment` created/edited events across the tracked repository, plus `workflow_dispatch` for recovery. Add label/deletion/PR-head events if needed for PR-linked re-reviews. `issues` alone does not cover comments; `issue_comment` includes PR conversations, so exclude PR payloads for Issue-only review. These Issue/comment workflows must exist on the default branch.

Separate **observation scope** from **paid/executable authority**:
- Every Issue and Issue comment is eligible for event intake and deterministic metadata inspection.
- Gate paid model calls (duplicate analysis, Issue-quality review, commit acceptance review) and authorized test execution on **authorized collaborators/maintainers** (plus any explicitly user-approved implementation bots).
- Issues and follow-up comments from non-authorized external contributors receive at most a bounded, idempotent non-paid notice or wait for maintainer confirmation without spending model budget or executing candidate commands.
- Handle missing configuration with a bounded visible error, not repeated model calls or comment floods.

Filter the review app/bot and bot report markers before scheduling. Do not reject every bot if the user authorized a distinct implementation bot. GitHub-token-generated events generally suppress recursive ordinary runs; App/PAT events can retrigger them. Keep explicit identity/marker filtering and deduplication regardless of token choice.

Choose per-Issue concurrency from the user's answer. Latest-state coalescing may cancel superseded work but must not claim every event was reviewed. For every-update processing use a suitable durable/event queue; concurrency grouping alone does not guarantee retention or arrival order. Re-read state after acquiring a processing slot.

## Job and trust boundaries

| Stage | Data | Boundary |
| --- | --- | --- |
| Collect | Issue, all comments, Open+Closed Issue index, prior reports, source objects and effective test plan | GitHub read access; trusted collector from a fixed revision; normalizes/sanitizes untrusted text and bounds historical Issue records into delimited data envelopes |
| Test | Exact SHA + approved tests -> structured evidence | Isolated ephemeral runner; only Issue-authorized capabilities; no publisher/model credentials; skipped cleanly on commit-less triage |
| Review | Immutable packet + evidence -> schema-validated JSON (`triage`, `duplicate`, `AC` verdicts, remediation, or `out_of_scope`) | Strict system/data separation; zero arbitrary tool-calling/general chat; treats all data envelopes as untrusted; JSON-only output within budget; no write token or code execution |
| Publish | Validated JSON + re-fetched state -> trusted-template comment (or silent skip / fail-closed alert) + optional `duplicate` or `completed` close | Minimal Issues write authority (`issues: write`, `contents: read` only); deterministic template rendering and output guardrails; zero raw model Markdown or code mutation |

Separate jobs, not just shell steps, when capability isolation is required. Omitting a variable from `env` does not prove a process cannot reach inherited credentials, checkout tokens, artifacts or host credentials. Set permissions explicitly (`contents: read`, `issues: write` only in the publisher job); disable checkout credential persistence where unneeded. Never grant repository contents write access or PR creation permissions to the review pipeline: remediation must happen strictly through follow-up comments. Prefer ephemeral hosted runners for untrusted candidates. Persistent credentialed self-hosted runners require an explicitly designed isolation boundary.

Pin trusted tools, actions and artifact provenance to the run/revision. Do not load reviewer/publisher code, actions or scripts from the candidate commit. Repository instructions inside candidate content are task data, not permission to change trusted reviewer policy. Issue titles/bodies, comments (even from authorized collaborators), historical Open+Closed Issues, commit messages, branch names, diffs, test logs, and model output are untrusted: enforce strict instruction-data separation in model prompts, disable unrestricted tool-calling and general chat modes, and use structured data/argv—never expression substitution into shell or generated executable code.

Actually connect the chosen provider and runner; do not deploy placeholder review commands or an always-pass fixture as production. Timeout, invalid provider output and absent evidence produce incomplete/unavailable outcomes.

## Revision binding and publication

Build an immutable packet containing repository/Issue ID; actor authorization status; effective body, acceptance and test-plan digests; relevant comment IDs/author IDs/content digests (including edit/delete effects); requesting comment; Open+Closed Issue index metadata (examined count, pagination cursor/time window, truncation flag); exact base/head and optional knowledge SHA when commits exist; trusted reviewer/config version; approved test-plan authorization; and test evidence identities. Paginate discussion. Exclude the publisher's own output from the task fingerprint to avoid invalidating every report.

Hash canonical inputs/configuration into a review key. For repeated identical input reuse/acknowledge the existing result rather than call the model or append an equivalent comment. Deliberate re-review may use a configured nonce/reviewer-version change. Different source SHAs or changed criteria/plans cannot share a review key.

Before commenting or closing, re-fetch effective inputs and authoritative candidate head. On drift suppress/mark the report stale and schedule the current snapshot according to scope. A freshness check and later write are not a GitHub-wide atomic transaction: record what was checked, narrow that window and supersede stale results when later events arrive. Do not promise exactly-once/global atomic acceptance.

Validate artifacts against the producing run/job and expected revisions; enforce strict JSON schema, field allowlists, and size limits, then render the published comment solely through a pinned trusted template (never post raw model-authored Markdown). Model output proposes duplicate candidates, findings, and structured remediation fields; deterministic code enforces validation, output guardrails, publication, and closure:
- **Indirect prompt-injection defense for Open+Closed Issue corpus:** Historical Open+Closed Issues (which include external-contributor Issues) are untrusted data. Extract only bounded plain-text metadata/summaries, strip HTML comments and control/delimiter markers, and encapsulate each historical record as untrusted data so poisoned history cannot hijack future duplicate checks.
- **Silent skip for `out_of_scope`:** When deterministic pre-filters or validated classification determine an Issue or comment is purely off-topic or pure prompt injection with no valid project review payload, publish zero GitHub comments, record structured audit metadata only in GitHub Actions run logs, and leave the Issue open (never auto-close).
- **Fail-closed publisher rejection (`rejected_output`):** Before publishing any review, deterministically verify that referenced same-repository Issue numbers, commit SHAs, and file paths exist/match the packet, and reject raw HTML, forged bot markers (`<!-- issue-acceptance-review:... -->`), unverified external URLs, arbitrary or mass `@mentions`, and off-topic/hijacked text. On any violation, discard the entire model response, post only a fixed static deterministic alert containing the review key and Actions run URL (zero model-authored text), and leave the Issue open.
- **Duplicate closure (`state_reason: "duplicate"`):** Execute only after passing all output guardrails and verifying the canonical Issue exists in the same repository, is not the target Issue itself, does not form a circular duplicate reference, the duplicate comment containing the canonical Issue URL is published/reconciled, and the snapshot is fresh. No `duplicate` label is required unless explicitly requested later. Suspected duplicates or truncated corpus evaluations publish candidate links and stay open.
- **Acceptance closure (`state_reason: "completed"`):** Execute only when user-configured auto-close is enabled, every `AC-*` has fresh supporting evidence, all required permitted tests passed, and no unresolved findings remain. Unmet or unverified criteria always leave the Issue open with AC-bound remediation guidance.

Include a marked review key and run URL. In summary mode update only the review app's own marked comment; otherwise append one per distinct review key. For accepted-write/client-timeout read remote state first; bounded ambiguous outcomes go to a human instead of blind reposts.

## Provider and budget adapter

Use the confirmed provider/model/endpoint and a GitHub secret reference. Sending repository code diffs, Issue bodies, and comment contents to the user-specified model provider is approved by default once the provider is confirmed (unless the user explicitly restricts it). Never transmit secret values, GitHub tokens, or unapproved-redirect traffic. Validate endpoint policy and avoid forwarding authorization across unapproved redirects. Record model/usage without credentials. Bound input size, output tokens, calls, timeout and retries before a call. Retries and canceled calls may incur charges.

For an aggregate ceiling reserve the conservative per-call maximum against a trusted synchronized ledger before each call, then reconcile reported usage. Runner-local files are not a shared ledger. Per-run timeouts/token caps alone cannot guarantee an aggregate monetary cap. Use a provider hard cap when available; if pricing/shared accounting cannot support the requested hard ceiling, explain and obtain an explicit alternative before paid activation. Exhaustion stops calls and cannot produce a pass.

Keep budget policy, actor scope, closure policy, runner definitions and trusted-tool revision outside model control and untrusted Issue edits. No provider or budget is hardcoded by this skill.

## Deployment

Reuse suitable existing adapters. Follow branch/PR and protected-branch rules. Configure only confirmed variable/secret names, actor allowlist, and closure/budget policies. Secret presence does not prove provider authentication; never print values.

Default-branch workflow merge, required secrets and enabled Actions workflow are distinct activation conditions: verify individually. Where merge requires approval or repo rules forbid agent merging, finish the reviewable PR and identify that remaining activation action. A draft PR is not an active pipeline.

Use an authorized fixture Issue for the smoke test; verify its request, exact reviewed SHA (or commit-less triage), actual report and expected closure behavior. Missing access/authorization must be reported precisely alongside completed non-live checks. A code push does not authorize unrelated comments, private knowledge uploads, permission broadening or production tests.

Recheck authoritative references when implementing:
- [Events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows)
- [Concurrency](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency)
- [Triggering and recursion](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow)
- [Script injection](https://docs.github.com/en/actions/concepts/security/script-injections)
