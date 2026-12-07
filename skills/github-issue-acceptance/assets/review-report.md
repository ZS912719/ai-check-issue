<!-- issue-acceptance-review:key=<review-key> -->

## Acceptance re-review: <verdict>

Reviewed `<repository>` Issue #<number>, base `<base-sha>` to head `<head-sha>`. Effective Issue snapshot: `<snapshot-digest>`. Test plan: `<plan-digest>`. Reviewer/configuration revision: `<reviewer-revision>`. Model: `<provider/model>`. Run: <Actions-run-link>.

### Acceptance and prior findings

| ID | Fixed / remaining / new / unverified | Revision-bound evidence |
| --- | --- | --- |
| <AC-or-finding-ID> | <status> | <file-at-SHA, location, observation, artifact> |

### Checks actually performed

| Authorized test ID | Environment and fixture/live mode | Result | Evidence |
| --- | --- | --- | --- |
| <test-ID> | <environment> | <pass/fail/skip/unrun> | <run/artifact> |

### Evidence boundaries

- What these checks prove: <specific observations>.
- What they do not prove: <remaining live/provider/account/device or other limitations>.
- First failures and reruns: <exact scopes/environments, or none>.
- Unresolved assumptions/decisions: <items, or none>.

### Outcome

<State the verdict, missing evidence or required correction. State whether auto-close is disabled, criteria are incomplete, or a fresh fully evidenced pass permits closure under configured policy. Do not claim closure until the API effect is confirmed.>
