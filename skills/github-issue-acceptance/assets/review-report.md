<!-- issue-acceptance-review:key=<review-key> -->
<!-- Trusted publisher note: render strictly from schema-validated JSON via this pinned template; never post raw model Markdown. Validate all referenced Issue numbers, commit SHAs, and file paths against the tracked repository, and reject raw HTML, forged bot markers, unverified external URLs, and arbitrary @mentions fail-closed. -->

## Acceptance re-review: <verdict>

Reviewed `<repository>` Issue #<number>, base `<base-sha-or-none>` to head `<head-sha-or-none>`. Effective Issue snapshot: `<snapshot-digest>`. Test plan: `<plan-digest-or-none>`. Reviewer/configuration revision: `<reviewer-revision>`. Model: `<provider/model>`. Run: <Actions-run-link>.

### Issue triage and duplicate check

- **Duplicate status:** <unique / suspected_duplicate / confirmed_duplicate>
- **Canonical original Issue:** <original-Issue-URL-or-none>
- **Historical corpus checked:** <open-and-closed-count-or-cursor-bounds; state explicitly if truncated>
- **Issue quality observations:** <single-responsibility, numbered AC completeness, non-goals, and test-plan clarity/approval status>

### Acceptance and prior findings

| ID | Fixed / remaining / new / unverified | Revision-bound evidence |
| --- | --- | --- |
| <AC-or-finding-ID> | <status> | <file-at-SHA, location, observation, artifact> |

### Actionable remediation guidance

| AC / Finding ID | Why unmet & exact location | Recommended fix direction | Required evidence for next review |
| --- | --- | --- | --- |
| <AC-or-finding-ID-or-none> | <SHA-and-file-location-with-gap> | <concrete-fix-guidance> | <specific-test-or-observation-needed> |

### Checks actually performed

| Authorized test ID | Environment and fixture/live mode | Result | Evidence |
| --- | --- | --- | --- |
| <test-ID> | <environment> | <pass/fail/skip/unrun> | <run/artifact> |

### Evidence boundaries

- What these checks prove: <specific observations>.
- What they do not prove: <remaining live/provider/account/device or corpus-coverage limitations>.
- First failures and reruns: <exact scopes/environments, or none>.
- Unresolved assumptions/decisions: <items, or none>.

### Outcome

<State the verdict, missing evidence, duplicate URL/closure, or required correction. Distinguish `duplicate` closure (`state_reason: duplicate`), `completed` closure (only if auto-close is enabled and a fresh fully evidenced pass is verified), `out_of_scope` (silently skipped on GitHub; logged only to Actions), `rejected_output` (fail-closed static deterministic alert only, zero model-authored text), and leaving the Issue open with remediation guidance. Do not claim closure until the API effect is confirmed.>
