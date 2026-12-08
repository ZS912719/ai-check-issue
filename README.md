<img src="assets/logo.png" alt="AI Check Issue logo" width="128" height="128">

# AI Check Issue

AI Check Issue is an agent skill that sets up a GitHub Actions pipeline to review all Issues and follow-up comments—performing Open+Closed duplicate checks (commenting canonical Issue URLs while leaving duplicates open for human confirmation), Issue-quality triage, commit acceptance verification against exact SHAs and Issue-authorized tests, and AC-bound remediation guidance without modifying repository code. On first use, the agent asks you for authorized collaborators/maintainers, model, budget, and `completed` auto-closure policy (with sending code diffs, Issue bodies, and comments to your selected provider approved by default), then adapts and verifies the pipeline for your repository.

Current release: [v0.2.0](https://github.com/ZS912719/ai-check-issue/releases/tag/v0.2.0). Download the [versioned skill ZIP](https://github.com/ZS912719/ai-check-issue/releases/download/v0.2.0/github-issue-acceptance-v0.2.0.zip) and its [SHA-256 checksum](https://github.com/ZS912719/ai-check-issue/releases/download/v0.2.0/github-issue-acceptance-v0.2.0.zip.sha256).

## What the skill enables

- Review **all Issues and all non-bot follow-up comments**, covering both commit-less Issue triage and commit/PR acceptance verification.
- Gate paid model calls and test runs on **authorized collaborators/maintainers**, while giving external contributors only a **purely static** bounded non-paid notice (never echoing untrusted Issue/comment text) or waiting for maintainer confirmation.
- Check new and updated Issues for duplicates against **all Open and Closed Issues** (recording corpus pagination/truncation bounds), plus single responsibility, `AC-*` completeness, explicit non-goals, and test-plan clarity.
- Verify any cited canonical Issue URL(s) exist in the same repository, post a follow-up comment referencing the original Issue URL(s), and **always leave duplicate Issues open for a human maintainer to confirm and close** (never auto-close duplicates).
- Locate relevant base and candidate commits, resolve branches or linked PRs to exact SHAs, and run only the tests authorized by the Issue's approved test plan.
- When commits fail acceptance criteria, post AC-bound remediation guidance (mapping each unmet `AC-*` ID to exact SHA, file location, unmet reason, fix direction, and required evidence) without ever editing business code, pushing commits, or opening PRs.
- Treat all Issue bodies, comments, PRs, commit messages, diffs, test logs, and historical Open+Closed Issues as strictly untrusted data wrapped in **per-run randomized nonce envelopes**; silently skip purely off-topic or pure prompt-injection inputs on GitHub (`out_of_scope`, Actions log only) only when deterministic checks confirm no linked commits/PRs, `AC-*` criteria, or test-plan artifacts exist (downgrading artifact-bearing `out_of_scope` classifications to `rejected_output`), and never generate project-unrelated replies.
- Render all reviews from schema-validated JSON with strict per-field length caps and table-cell escaping via a pinned trusted template, enforcing fail-closed output guardrails (`rejected_output`: rejecting raw HTML, Markdown image exfiltration `![...](...)`, reference/autolink/unverified external URLs, forged bot markers, mass `@mentions`, line-leading `/slash` bot commands, `Closes/Fixes/Resolves #N` keywords, or invalid repo references).
- Bind reviews to source revisions and Issue snapshots; require verified maintainer approval matching both `criteria_digest` and `test_plan_digest` before `completed` auto-closure, require verified publisher App/bot identity before trusting review markers, isolate candidate test jobs with `cache-mode: none` across all triggers and reusable workflows, enforce model/budget ceilings, and leave duplicates or unapproved criteria edits open.

This repository distributes instructions, references, and templates. The skill directs an agent to implement or integrate the actual workflow and provider adapter in each target repository. Installing it alone does not activate GitHub Actions, create credentials, or deploy a universal reviewer.

## Install in Codex

### Install with a prompt

In Codex, invoke its skill installer:

```text
Use $skill-installer to install the github-issue-acceptance skill
from https://github.com/ZS912719/ai-check-issue,
at repository path skills/github-issue-acceptance.
Use Git ref v0.2.0 for the published version.
Preserve the complete skill directory, including references and assets.
If that skill is already installed, ask before replacing it.
```

### Install from the command line

You need Git and a local Codex installation. These commands use Codex's documented user-level skill directory, `~/.agents/skills`. A project-scoped installation can instead use `.agents/skills` inside the target project. See the [Codex skill documentation](https://developers.openai.com/codex/skills/).

**macOS / Linux / Git Bash**

```bash
git clone --branch v0.2.0 --single-branch https://github.com/ZS912719/ai-check-issue.git
destination="$HOME/.agents/skills/github-issue-acceptance"
if [ -e "$destination" ]; then
  printf '%s\n' "Skill already exists; review it before replacing it."
  exit 1
fi
mkdir -p "$HOME/.agents/skills"
cp -R ai-check-issue/skills/github-issue-acceptance "$destination"
```

**Windows PowerShell**

```powershell
git clone --branch v0.2.0 --single-branch https://github.com/ZS912719/ai-check-issue.git
if ($LASTEXITCODE -ne 0) { throw 'Clone failed.' }
$skillDestination = Join-Path $HOME '.agents/skills/github-issue-acceptance'
if (Test-Path -LiteralPath $skillDestination) {
    throw 'Skill already exists; review it before replacing it.'
}
New-Item -ItemType Directory -Force (Split-Path -Parent $skillDestination) | Out-Null
Copy-Item -LiteralPath 'ai-check-issue/skills/github-issue-acceptance' -Destination $skillDestination -Recurse
```

If your Codex distribution uses a different managed skill location, use its bundled installer or configured skill directory. Keep only the intended copy available to avoid duplicate skill entries.

For archive installation of the published release, download [github-issue-acceptance-v0.2.0.zip](https://github.com/ZS912719/ai-check-issue/releases/download/v0.2.0/github-issue-acceptance-v0.2.0.zip), verify it against [the SHA-256 checksum](https://github.com/ZS912719/ai-check-issue/releases/download/v0.2.0/github-issue-acceptance-v0.2.0.zip.sha256), and extract the complete `github-issue-acceptance` folder into your skill directory. The archive has the same skill files as `skills/github-issue-acceptance` at tag `v0.2.0`.

The [source-tree ZIP](dist/github-issue-acceptance.zip) and [checksum](dist/github-issue-acceptance.zip.sha256) are also available. Prefer the tagged release when you need a reproducible installation; `main` may change after a release.

## Invoke the skill

Open the project you want to configure and send:

```text
Use $github-issue-acceptance to set up an Issue triage and acceptance
re-review pipeline for all Issues and follow-up comments in the GitHub
repository tracked by this project.
First ask me about authorized collaborators/maintainers, model, budget,
test authorization, automatic comments, and whether accepted Issues should
close automatically as completed.
Follow this repository's contribution and branch-protection rules.
```

For a specific repository, include `owner/repository` explicitly. Sending repository code diffs, Issue bodies, and comment contents to your selected model provider is approved by default unless you specify otherwise. The setup agent should confirm:

| Decision | Who supplies it |
| --- | --- |
| Repository, default branch, authorized collaborators/maintainers, and coalescing mode | You (scope is fixed to all Issues and follow-up comments) |
| Provider, exact model, endpoint, and secret name | You (diffs, Issues, and comments to the chosen provider are approved by default) |
| Per-review and aggregate budget, accounting period, call limits, and retries | You |
| Allowed tests and their execution capabilities | The Issue's maintainer-approved test plan |
| Automatic comments and `completed` auto-closure after a fully evidenced pass | You (duplicates always remain comment-only and open for human closure) |
| Authorized fixture Issue and live smoke-test boundary | You and its Issue test plan |

Use GitHub's secret settings for credential values. The skill does not ask you to paste secrets into a prompt or commit them.

An agent should continue through implementation and authorized deployment after these choices are settled. If a default-branch merge, credential, or permission is still missing, it must report the setup as pending activation and identify the remaining action.

## Issue writing conventions

The package includes:

- [An Issue form](skills/github-issue-acceptance/assets/acceptance-issue.yml) for one responsibility, explicit scope, numbered acceptance criteria, exceptions, delivery revisions, ownership, and an authorized test plan.
- [A review-request comment template](skills/github-issue-acceptance/assets/review-request.md) linking exact base/head SHAs and the prior finding IDs addressed.
- [A review-report template](skills/github-issue-acceptance/assets/review-report.md) for duplicate/triage status, revision-bound findings, AC-bound remediation guidance, checks actually performed, and evidence limitations.
- [The full Issue contract](skills/github-issue-acceptance/references/issue-contract.md), including comment-only duplicate reporting, external contributor gating, untrusted-data isolation, remediation guidance, test-plan approval, and closure requirements.

Use stable identifiers such as `AC-1` for acceptance criteria and retain finding IDs between review rounds. Every validation scenario states both what it proves and what it does not prove. Test plans specify permitted commands, setup steps, environments, timeouts, network access, secret names, paid calls, and required evidence.

A comment containing a command is not sufficient authorization to execute it. A missing test plan does not permit the agent to choose a larger test suite. An explicitly empty test plan does not mean tests passed. Required physical-device, provider, or permission evidence cannot be inferred from local mocks.

## How the deployed workflow is organized

```mermaid
flowchart LR
    U[Issue or follow-up comment] --> A{Authorized actor?}
    A -->|No| N[Post purely static non-paid notice]
    A -->|Yes| C[Collect and wrap all fields in randomized nonce envelopes]
    C --> T[Run Issue-authorized tests if commits exist]
    T --> R[Review with strict instruction-data separation -> JSON]
    R --> S{Guarded out_of_scope without repo artifacts?}
    S -->|Yes| SK[Silent skip on GitHub - log in Actions only]
    S -->|No| V[Validate JSON, escaping, guardrails, and freshness]
    V -->|Guardrail fail| RO[Fail closed: post static alert only]
    V -->|Duplicate found| DC[Comment original URL and leave open for human]
    V -->|Valid review| M{All ACs met with fresh evidence?}
    M -->|No| G[Post AC-bound remediation guidance and leave open]
    M -->|Yes| P{Auto-close completed enabled?}
    P -->|Yes| X[Close as completed]
    P -->|No| O[Post pass review and leave open]
```

The setup agent separates trusted collection, candidate-code testing, model review, and publication. All Issue bodies, comments (even from authorized collaborators), PRs, commit messages, diffs, test logs, and historical Open+Closed Issues are wrapped in per-run randomized nonce envelopes as strictly untrusted data with zero general-chatbot capabilities. Candidate code receives neither publisher credentials nor model secrets, and the workflow uses read-only repository contents (`contents: read`) so it never edits code, pushes commits, or opens PRs. The model emits schema-validated JSON proposing duplicate candidates, findings, and remediation fields; deterministic policy renders and escapes the pinned template, enforces fail-closed output guardrails (rejecting Markdown table breakout, image exfiltration, external URLs, bot `/slash` commands, and closing keywords), keeps duplicates open for human closure, and restricts automated closure solely to opted-in `completed` passes.

Issue comments and Issue-body changes use separate GitHub events. Relevant workflows must be active on the default branch. The agent also resolves how PR pushes request a new Issue review, whether updates are coalesced, and how duplicate or uncertain publications are reconciled. See [workflow design](skills/github-issue-acceptance/references/workflow-design.md).

## Technology choices and rationale

- **Agent Skills package (`SKILL.md` + `references/` + `assets/`):** Portable across Codex, Claude Code, OpenCode, and manual agent harnesses without requiring a custom runtime SDK or language-specific lock-in.
- **GitHub Actions event separation (`issues`, `issue_comment`, `workflow_dispatch`) with isolated jobs:** Native GitHub event coverage for all Issues and follow-up comments while isolating untrusted candidate test execution from publisher tokens and model API keys.
- **Deterministic policy gate over advisory model output:** Keeps `completed` closures (requiring verified maintainer approval bound to both `criteria_digest` and `test_plan_digest`, while prohibiting automatic `duplicate` closures), verified publisher App/bot identity checks for review markers, budget reservations, and snapshot freshness under deterministic checks rather than model assertions.
- **Candidate cache isolation (`cache-mode: none` default):** Prevents untrusted candidate test jobs from writing shared GitHub Actions caches later restored by privileged workflows across normal events, `workflow_dispatch` manual recovery, reusable `workflow_call` workflows, and reused `setup-*` actions, failing closed when platform cache controls are unavailable.
- **Untrusted-data isolation and fail-closed JSON template publishing:** Wraps all untrusted inputs in per-run randomized nonce envelopes, guards `out_of_scope` silent skips against commit/AC-bearing Issues, escapes table cells, and renders only grounded JSON fields—discarding hijacked or guardrail-violating output (`rejected_output`) in favor of a static alert.
- **Read-only repository permissions (`contents: read`):** Enforces the non-goal that the reviewer guides fixes via AC-bound follow-up comments rather than mutating repository code or opening PRs.

## Other agent harnesses

Copy the entire skill directory, rather than only `SKILL.md`, so relative references and templates remain available.

| Harness | Suggested installation | Invocation |
| --- | --- | --- |
| Claude Code | `~/.claude/skills/github-issue-acceptance` for personal use, or `.claude/skills/github-issue-acceptance` in a project | `/github-issue-acceptance` followed by the target repository and setup request |
| OpenCode | `~/.config/opencode/skills/github-issue-acceptance` for personal use, or `.opencode/skills/github-issue-acceptance` in a project | Ask the agent to load the `github-issue-acceptance` skill; use the invocation supported by your installed version |
| Other harnesses with Agent Skills support | Use the harness's documented skill discovery directory and preserve this folder structure | Use that harness's skill command or explicit skill name |
| Harnesses without skill discovery | Make the folder available in the workspace and explicitly instruct the agent to read `SKILL.md` and its linked resources | This is manual loading; automatic discovery and Codex UI metadata may not apply |

These are installation suggestions based on [Claude Code's skill documentation](https://code.claude.com/docs/en/skills) and [OpenCode's skill documentation](https://opencode.ai/docs/skills/). They have not been tested end to end in those harnesses. The optional `agents/openai.yaml` file supplies Codex-facing metadata; other harnesses may ignore it.

## Package structure

```text
skills/github-issue-acceptance/
  SKILL.md
  LICENSE
  agents/openai.yaml
  assets/
    acceptance-issue.yml
    review-request.md
    review-report.md
  references/
    issue-contract.md
    workflow-design.md
    verification.md
dist/
  github-issue-acceptance.zip
  github-issue-acceptance.zip.sha256
```

## Verification and limitations

Skill structure, YAML examples, relative links, English-only content, archive integrity, and installation file layout are checked during packaging. The [verification guide](skills/github-issue-acceptance/references/verification.md) defines behavioral cases for an agent implementing a target repository's workflow.

Packaging checks do not prove a live GitHub deployment, provider authentication, budget enforcement, automatic closure, or compatibility with every harness. Each target repository needs its own authorized validation and smoke test. This package makes no distributed exactly-once or unrestricted sandboxing guarantee.

## License

[MIT](LICENSE). A copy is included in the installable skill directory and ZIP package.
