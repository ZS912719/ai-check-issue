<img src="assets/logo.png" alt="AI Check Issue logo" width="128" height="128">

# AI Check Issue

AI Check Issue is an agent skill and reusable GitHub Actions governance engine that sets up a prompt-injection-hardened Issue triage, acceptance re-review, and PR duplicate-gate pipeline—verifying operator `admin` permission for fail-closed additive `main` branch protection, evaluating Issues against Open Milestones (with opt-in `not_planned` closure), checking duplicates across Open+Closed Issues, enforcing a fail-closed PR duplicate-functionality Required Status Check, verifying commits against exact SHAs and Issue-authorized tests, and posting AC-bound remediation guidance without modifying repository code. On first use, it defaults unspecified model selection to `deepseek`/`deepseek-flash` (Thinking Mode enabled, `max_output_tokens: 8192`) and offers curated onboarding presets while explicitly confirming authorized collaborators/maintainers, budget ceilings, PR gate settings, and `completed` / `not_planned` closure policies before deploying either the SHA-pinned reusable workflow or standalone pipeline.

Latest published GitHub Release: [v0.2.0](https://github.com/ZS912719/ai-check-issue/releases/tag/v0.2.0) ([versioned ZIP](https://github.com/ZS912719/ai-check-issue/releases/download/v0.2.0/github-issue-acceptance-v0.2.0.zip) and [SHA-256 checksum](https://github.com/ZS912719/ai-check-issue/releases/download/v0.2.0/github-issue-acceptance-v0.2.0.zip.sha256)). Source-tree `main` and [dist/github-issue-acceptance.zip](dist/github-issue-acceptance.zip) carry the updated `0.4.0` package alongside the runnable reusable workflow ([issue-acceptance-reusable.yml](.github/workflows/issue-acceptance-reusable.yml)) and Python engine ([engine/issue_acceptance/](engine/issue_acceptance/cli.py)).

## What the skill enables

- **Versioned Reusable Workflow & standalone fallback:** Deploy lightweight callers referencing the SHA-pinned reusable workflow ([issue-acceptance-reusable.yml](.github/workflows/issue-acceptance-reusable.yml)) backed by [the stdlib review engine](engine/issue_acceptance/cli.py), storing only `.github/issue-acceptance/config.json`, optional `.github/issue-acceptance/test-registry.json` on the default branch, and templates—or fall back to standalone per-repository generation when org policy disallows external reusable workflows. Both modes propagate `cache-mode: none`, isolate secrets to `review` and `issues: write` to `publish`, and recommend Node 24-compatible actions (`actions/checkout@v7`, `actions/setup-python@v7`, `actions/upload-artifact@v7`, `actions/download-artifact@v8`).
- **Default `deepseek-flash` & thinking-model guardrails:** Defaults unspecified model selection to `deepseek`/`deepseek-flash` (`https://api.deepseek.com/chat/completions`, `DEEPSEEK_API_KEY`, Thinking Mode preserved, `max_output_tokens: 8192`) with explicit override support, mandatory explicit confirmation for budgets and closure policies, pre-deployment API Model ID checks, safe stripping of optional outer ```` ```json ```` fences, redacted HTTP 4xx/5xx error logging, and `finish_reason`/`completion_tokens` diagnostics on malformed JSON.
- **Read-only Actions integration resilience:** Falls back on HTTP `403` from `/collaborators/{actor}/permission` to GitHub server-side `author_association` (`OWNER`, `MEMBER`, `COLLABORATOR`) and `workflow_dispatch` on personal repos while preserving `contents: read` (keeping `NONE`/`CONTRIBUTOR` and unverified bots blocked, and documenting multi-role org trade-offs), treats empty/unset `vars.*` strings cleanly as fallback to `config.json`, and accepts either `head.sha` or `merge_commit_sha` for merged PRs (`merged: true`).
- **Security-first soft prose clamping & clean history:** Scans the **entire raw string** of every model-authored field against all prohibited patterns and grounded packet citations before deterministically soft-clamping benign verbose prose (`800`/`500`/`300` chars) with no hard rejection cap on clean prose after full-string security checks pass, while excluding verified-publisher halted placeholder comments (`unavailable`, `rejected_output`, `budget_exhausted`, `stale`) from subsequent model prompts.
- **Maintainer UX & billing accuracy:** Renders deterministic copy-ready `approve-acceptance: criteria_digest=<hex> test_plan_digest=<hex>` blocks when approval is pending or invalidated (strictly non-authorizing inside bot comments or Issue bodies), provides curated onboarding presets (*Low-Budget Observation*, *Team Standard*, *Strict Public OSS*), documents metadata-only / `workflow_run` PR-push triggers and `silent_wait` endorsement, and distinguishes confirmed `non_billed` rejections (`missing_secret`, local redirect block, HTTP `400`/`401`/`403`, `budget_exhausted`) from `potentially_billed` calls in conservative daily UTC accounting.

- **Fail-closed repository governance gate:** Deterministically verifies via trusted GitHub API metadata that the invoking setup operator holds `admin` permission, applies or verifies **additive (non-weakening)** `main` branch protection (PR merges, Required Status Checks wired to the PR duplicate gate, no force push, no branch deletion, strictly preserving stricter existing rules/rulesets), halts deployment immediately with zero partial activation if `admin` permission is missing or the API fails, and isolates setup-time `admin` authority from runtime least-privilege workflow tokens (`contents: read`).
- **Open-Milestone roadmap triage:** Collects all **Open Milestones** (titles and descriptions) via paginated API calls in randomized nonce envelopes, ignores Closed Milestones, skips rejection cleanly when zero Open Milestones exist, deterministically exempts any Issue already assigned to a Milestone by a maintainer, and supports explicit user opt-in to close verified off-roadmap Issues as `state_reason: "not_planned"` after posting a deterministic comment (failing closed/leaving open on truncation, drift, API errors, or `rejected_output`).
- **Fail-closed PR duplicate-functionality merge gate:** Evaluates `pull_request` diffs (`base_sha..head_sha`) against **Open PRs**, **recently merged PRs** (within a configurable recency/count window), and **Open/Closed Issues**, verifies same-repository non-self `head_sha`-bound citations, publishes a named GitHub Actions **Required Status Check** plus a deterministic comment ([pr-gate-report.md](skills/github-issue-acceptance/assets/pr-gate-report.md)), isolates fork PRs from secrets (forbidding `pull_request_target` code checkout), never auto-closes/auto-merges/edits PRs, and fails closed (blocks merge) on timeouts, budget exhaustion, corpus truncation, head SHA drift, or `rejected_output`.
- Review **all Issues and all non-bot follow-up comments**, covering both commit-less Issue triage and commit/PR acceptance verification.
- Gate paid model calls and test runs on **authorized collaborators/maintainers**, while giving external contributors only a **purely static** bounded non-paid notice (never echoing untrusted Issue/comment text) or waiting for maintainer confirmation.
- Check new and updated Issues for duplicates against **all Open and Closed Issues** (recording corpus pagination/truncation bounds), plus single responsibility, `AC-*` completeness, explicit non-goals, and test-plan clarity.
- Verify any cited canonical Issue URL(s) exist in the same repository, post a follow-up comment referencing the original Issue URL(s), and **always leave duplicate Issues open for a human maintainer to confirm and close** (never auto-close duplicates).
- Locate relevant base and candidate commits, resolve branches or linked PRs to exact SHAs, and run only the tests authorized by the Issue's approved test plan.
- When commits fail acceptance criteria, post AC-bound remediation guidance (mapping each unmet `AC-*` ID to exact SHA, file location, unmet reason, fix direction, and required evidence) without ever editing business code, pushing commits, or opening PRs.
- Treat all Issue bodies, comments, Open Milestones, PRs, commit messages, diffs, test logs, and historical Open+Closed Issues as strictly untrusted data wrapped in **per-run randomized nonce envelopes**; silently skip purely off-topic or pure prompt-injection inputs on GitHub (`out_of_scope`, Actions log only) only when deterministic checks confirm no linked commits/PRs, `AC-*` criteria, or test-plan artifacts exist (downgrading artifact-bearing `out_of_scope` classifications to `rejected_output`), and never generate project-unrelated replies.
- Render all reviews from schema-validated JSON with strict per-field length caps and table-cell escaping via pinned trusted templates, enforcing fail-closed output guardrails (`rejected_output`: rejecting raw HTML, Markdown image exfiltration `![...](...)`, reference/autolink/unverified external URLs, forged bot markers, mass `@mentions`, line-leading `/slash` bot commands, `Closes/Fixes/Resolves #N` keywords, or invalid repo references).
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

For archive installation of the latest published GitHub release, download [github-issue-acceptance-v0.2.0.zip](https://github.com/ZS912719/ai-check-issue/releases/download/v0.2.0/github-issue-acceptance-v0.2.0.zip), verify it against [the SHA-256 checksum](https://github.com/ZS912719/ai-check-issue/releases/download/v0.2.0/github-issue-acceptance-v0.2.0.zip.sha256), and extract the complete `github-issue-acceptance` folder into your skill directory. The archive has the same skill files as `skills/github-issue-acceptance` at tag `v0.2.0`.

The [source-tree ZIP](dist/github-issue-acceptance.zip) and [checksum](dist/github-issue-acceptance.zip.sha256) on `main` contain the updated `0.4.0` package (10 files). Prefer a tagged release when you need an immutable release artifact; `main` evolves between releases.

## Invoke the skill

Open the project you want to configure and send:

```text
Use $github-issue-acceptance to set up a governance-protected Issue triage,
acceptance re-review, and PR duplicate-gate pipeline for all Issues,
follow-up comments, and pull requests in the GitHub repository tracked by
this project.
First verify my repository admin permission for additive main protection, and
ask me about authorized collaborators/maintainers, model, budget, PR gate
status check and merged-PR window, test authorization, automatic comments,
and completed / not_planned closure policies.
Follow this repository's contribution and branch-protection rules.
```

For a specific repository, include `owner/repository` explicitly. Sending repository code diffs, Issue bodies, PR metadata, and comment contents to your selected model provider is approved by default unless you specify otherwise. The setup agent should confirm:

| Decision | Who supplies it |
| --- | --- |
| Repository, default branch (`main`), verified operator `admin` governance gate, authorized collaborators/maintainers, and coalescing mode | You + deterministic GitHub API `admin` check (fail-closed if missing or API fails) |
| PR duplicate gate Required Status Check name, recently merged PR window, and fork PR isolation mode | You (isolated read-only `pull_request` artifact handoff or maintainer-gated rerun) |
| Provider, exact model, endpoint, and secret name | Defaults to `deepseek` / `deepseek-flash` (`https://api.deepseek.com/chat/completions`, `DEEPSEEK_API_KEY`, Thinking Mode enabled, `max_output_tokens: 8192`) if unspecified, or your explicit override (diffs, Issues, PR metadata, and comments to the chosen provider are approved by default) |
| Onboarding preset, per-review and aggregate budget, accounting period, call limits, and retries | You (optional preset baseline such as *Low-Budget Observation*, *Team Standard*, or *Strict Public OSS*, with explicit budget confirmation always required) |
| Allowed tests and their execution capabilities | The Issue's maintainer-approved test plan |
| Automatic comments, `completed` auto-closure, and off-roadmap `not_planned` auto-closure | You (both opt-in with no silent default; duplicates always remain comment-only and open; maintainer-assigned Milestones exempt Issues from `not_planned`) |
| Authorized fixture Issue and live smoke-test boundary | You and its Issue test plan |

Use GitHub's secret settings for credential values. The skill does not ask you to paste secrets into a prompt or commit them.

An agent should continue through implementation and authorized deployment after these choices are settled. If a default-branch merge, credential, or permission is still missing, it must report the setup as pending activation and identify the remaining action.

## Issue writing conventions

The package includes:

- [An Issue form](skills/github-issue-acceptance/assets/acceptance-issue.yml) for one responsibility, explicit scope, numbered acceptance criteria, exceptions, delivery revisions, ownership, and an authorized test plan.
- [A review-request comment template](skills/github-issue-acceptance/assets/review-request.md) linking exact base/head SHAs and the prior finding IDs addressed.
- [A review-report template](skills/github-issue-acceptance/assets/review-report.md) for duplicate/triage status, Open-Milestone roadmap alignment, revision-bound findings, AC-bound remediation guidance, checks actually performed, and evidence limitations.
- [A PR gate report template](skills/github-issue-acceptance/assets/pr-gate-report.md) for cross-PR and Issue duplicate-functionality gating, corpus bounds, verified same-repo citations, and fail-closed Required Status Check decisions.
- [The full Issue and PR gate contract](skills/github-issue-acceptance/references/issue-contract.md), including governance baselines, Open-Milestone roadmap rules, comment-only duplicate reporting, PR duplicate gating, external contributor gating, untrusted-data isolation, remediation guidance, test-plan approval, and closure requirements.

Use stable identifiers such as `AC-1` for acceptance criteria and retain finding IDs between review rounds. Every validation scenario states both what it proves and what it does not prove. Test plans specify permitted commands, setup steps, environments, timeouts, network access, secret names, paid calls, and required evidence.

A comment containing a command is not sufficient authorization to execute it. A missing test plan does not permit the agent to choose a larger test suite. An explicitly empty test plan does not mean tests passed. Required physical-device, provider, or permission evidence cannot be inferred from local mocks.

## How the deployed workflow is organized

```mermaid
flowchart TD
    G0["Setup operator"] --> G1{"Verified repo admin + additive main protection?"}
    G1 -->|No / API fail| GH["Fail closed: halt deployment with zero partial activation"]
    G1 -->|Yes| G2["Deploy least-privilege workflows and wire PR Required Status Check"]

    U["Issue or follow-up comment"] --> A{"Authorized actor?"}
    A -->|No| N["Post purely static non-paid notice"]
    A -->|Yes| C["Collect Issue, Open Milestones, Open+Closed index in nonce envelopes"]
    C --> T["Run Issue-authorized tests with cache-mode: none if commits exist"]
    T --> R["Review with strict instruction-data separation -> JSON"]
    R --> S{"Guarded out_of_scope without repo artifacts?"}
    S -->|Yes| SK["Silent skip on GitHub - log in Actions only"]
    S -->|No| V["Validate JSON, escaping, guardrails, and snapshot freshness"]
    V -->|Guardrail fail| RO["Fail closed: post static alert only"]
    V -->|Duplicate found| DC["Comment verified original URL and leave open for human"]
    V -->|Off-roadmap + opt-in + no maintainer Milestone| NP["Post Milestone rationale and close as not_planned"]
    V -->|Valid review| M{"All ACs met with fresh evidence?"}
    M -->|No| G["Post AC-bound remediation guidance and leave open"]
    M -->|Yes| P{"Auto-close completed + dual digest approvals?"}
    P -->|Yes| X["Close as completed"]
    P -->|No| O["Post pass review and leave open"]

    PR["Pull request opened or updated"] --> PRC["Collect base..head diff, Open PRs, recently merged PRs, Open+Closed Issues"]
    PRC --> PRR["Isolated comparison -> JSON + verified same-repo citations"]
    PRR --> PRV{"Valid output, fresh head SHA, and complete corpus?"}
    PRV -->|No / error / drift| PRB["Fail closed: Required Status Check FAILS to block merge"]
    PRV -->|Duplicate detected| PRD["Required Status Check FAILS + comment verified URLs without closing PR"]
    PRV -->|Non-duplicate| PRP["Required Status Check PASSES + deterministic PR comment"]
```

The setup agent enforces a fail-closed governance gate (deterministic `admin` check plus additive `main` branch protection before any remote setup mutation) and separates trusted collection, candidate-code testing, model review, PR duplicate gating, and publication. All Issue bodies, comments (even from authorized collaborators), Open Milestones, PRs, commit messages, diffs, test logs, and historical Open+Closed Issues are wrapped in per-run randomized nonce envelopes as strictly untrusted data with zero general-chatbot capabilities. Candidate code and fork PR payloads receive neither publisher credentials nor model secrets, and runtime workflows operate with least-privilege permissions (`contents: read` / narrow job-scoped write authority, never `admin`). The model emits schema-validated JSON proposing duplicate candidates, roadmap alignment, findings, and remediation fields; deterministic code renders and escapes pinned templates, enforces fail-closed output guardrails and Required Status Check blocking, exempts maintainer-milestoned Issues from automatic `not_planned` rejection, keeps duplicates open for human closure, and restricts automated `completed` closure solely to dual-digest-approved passes.

Issue comments and Issue-body changes use separate GitHub events. Relevant workflows must be active on the default branch. The agent also resolves how PR pushes request a new Issue review, whether updates are coalesced, and how duplicate or uncertain publications are reconciled. See [workflow design](skills/github-issue-acceptance/references/workflow-design.md).

## Technology choices and rationale

- **Agent Skills package (`SKILL.md` + `references/` + `assets/`) + SHA-pinned Reusable Workflow:** Portable across Codex, Claude Code, OpenCode, and manual agent harnesses, paired with a zero-dependency pure-stdlib reusable workflow engine ([issue-acceptance-reusable.yml](.github/workflows/issue-acceptance-reusable.yml) and [engine/issue_acceptance/](engine/issue_acceptance/cli.py)) so adopting repositories avoid duplicating ~3,000 lines of engine code (while keeping standalone generation as a fallback).
- **Default `deepseek-flash` with Thinking Mode budgeting and safe JSON parsing:** Preserves reasoning quality (`max_output_tokens: 8192`) when unspecified while verifying exact API Model IDs pre-deployment, stripping outer ```` ```json ```` fences, redacting HTTP 4xx/5xx messages, and emitting `finish_reason`/`completion_tokens` diagnostics on malformed outputs.
- **Read-only `GITHUB_TOKEN` collaborator fallback & merged-PR SHA handling:** Preserves `contents: read` on `collect` via HTTP `403` `author_association`/`workflow_dispatch` fallback (keeping external `NONE`/`CONTRIBUTOR` and unverified bots blocked), falls back cleanly on unset `vars.*`, and accepts `merge_commit_sha` alongside `head.sha` on merged PRs.
- **Security-first soft prose clamping & non-billed ledger classification:** Scans full raw strings for prohibited patterns and grounded references before soft-clamping benign prose, excludes halted placeholder reports (`unavailable`, `rejected_output`, `budget_exhausted`, `stale`) from model history, and distinguishes confirmed `non_billed` errors from `potentially_billed` calls in conservative UTC-day accounting.
- **Fail-closed governance & additive `main` protection:** Verifies operator `admin` permission via trusted GitHub API metadata and applies non-weakening branch protection before deployment, preventing partial activation or runtime `admin` token exposure.
- **GitHub Actions event separation (`issues`, `issue_comment`, `pull_request`, `workflow_dispatch`) with isolated jobs:** Native GitHub event coverage for all Issues, follow-up comments, and PR duplicate merge gating while isolating untrusted candidate/fork code from publisher tokens and model API keys (prohibiting `pull_request_target` code checkout).
- **Deterministic policy gate over advisory model output:** Keeps `completed` closures (requiring verified maintainer approval bound to both `criteria_digest` and `test_plan_digest`), opt-in `not_planned` off-roadmap closures (with maintainer-Milestone exemption and zero-Milestone skip), PR Required Status Check pass/block decisions, verified same-repo citation checks, verified publisher App/bot identity checks, budget reservations, and snapshot freshness under deterministic code rather than model assertions.
- **Candidate cache isolation (`cache-mode: none` default):** Prevents untrusted candidate test jobs from writing shared GitHub Actions caches later restored by privileged workflows across normal events, `workflow_dispatch` manual recovery, reusable `workflow_call` workflows, and reused `setup-*` actions, failing closed when platform cache controls are unavailable.
- **Untrusted-data isolation and fail-closed JSON template publishing:** Wraps all untrusted inputs (including Open Milestones and PR corpora) in per-run randomized nonce envelopes, guards `out_of_scope` silent skips against commit/AC-bearing Issues, escapes table cells, and renders only grounded JSON fields—discarding hijacked or guardrail-violating output (`rejected_output`) in favor of a static alert (and failing closed on PR merges).
- **Least-privilege runtime permissions (`contents: read`):** Enforces the non-goal that the reviewer guides fixes via AC-bound follow-up comments and Required Status Checks rather than mutating repository code or auto-merging PRs.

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
.github/workflows/
  issue-acceptance-reusable.yml
engine/
  __init__.py
  issue_acceptance/
    __init__.py
    cli.py
    config.py
    github_api.py
    guardrails.py
    parser.py
    provider.py
    sanitizer.py
    test_runner.py
tests/
  test_reusable_engine.py
skills/github-issue-acceptance/
  SKILL.md
  LICENSE
  agents/openai.yaml
  assets/
    acceptance-issue.yml
    pr-gate-report.md
    review-report.md
    review-request.md
  references/
    issue-contract.md
    workflow-design.md
    verification.md
dist/
  github-issue-acceptance.zip
  github-issue-acceptance.zip.sha256
```

## Verification and limitations

The daily budget ledger validates run and job identities, timezone-aware run dates, and review execution metadata before excluding records. Missing, malformed, or conflicting accounting metadata stops new provider calls; valid dates are normalized to UTC, and confirmed non-billed, skipped, and not-yet-started jobs retain their documented treatment.

Skill structure, YAML examples, reusable workflow YAML, Codex UI metadata constraints (including a 25–64 character short description), relative links, English-only content, archive integrity, and installation file layout are checked during packaging alongside offline `unittest` coverage ([test_reusable_engine.py](tests/test_reusable_engine.py)) for [engine/issue_acceptance/](engine/issue_acceptance/cli.py). The [verification guide](skills/github-issue-acceptance/references/verification.md) defines behavioral and authoring self-check cases for governance (#4), Open-Milestone roadmap triage (#5), fail-closed PR duplicate gating (#6), and all v0.4.0 improvements (#9–#14), explicitly distinguishing what offline checks prove from what they do not prove.

Packaging and offline unit checks do not prove a live GitHub deployment, live GitHub Branch Protection / Rulesets API success under a specific repository plan or organization policy, live DeepSeek API availability/latency/billing, live GitHub Actions runner or multi-role org collaborator behavior, OS/container isolation beyond trusted test registries and `cache-mode: none`, prevention of manual admin overrides outside the workflow, or compatibility with every harness. Each target repository needs its own authorized validation and smoke test. This package makes no distributed exactly-once or unrestricted sandboxing guarantee.

## License

[MIT](LICENSE). A copy is included in the installable skill directory and ZIP package.
