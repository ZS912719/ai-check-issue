# AI Check Issue

AI Check Issue is an agent skill that sets up a GitHub Actions pipeline to review Issue updates and follow-up comments against exact commits, run Issue-authorized tests, publish acceptance findings, and optionally close accepted Issues. On first use, the agent asks you to choose the model, budget, repository scope, and automatic closure policy, then adapts and verifies the pipeline for your repository.

Current release: [v0.1.0](https://github.com/ZS912719/ai-check-issue/releases/tag/v0.1.0). Download the [versioned skill ZIP](https://github.com/ZS912719/ai-check-issue/releases/download/v0.1.0/github-issue-acceptance-v0.1.0.zip) and its [SHA-256 checksum](https://github.com/ZS912719/ai-check-issue/releases/download/v0.1.0/github-issue-acceptance-v0.1.0.zip.sha256).

## What the skill enables

- Read an Issue's acceptance criteria, complete discussion, implementation follow-ups, and prior review findings.
- Locate the relevant base and candidate commits, resolve branches or linked PRs to exact SHAs, and request clarification when the target is ambiguous.
- Run only the tests authorized by the Issue's approved test plan, including its environment, setup, network, credential, timeout, and live-operation boundaries.
- Re-review previous findings and report what is fixed, what remains, new findings, failed checks, and missing evidence.
- Bind reviews to the source revisions and Issue snapshot; reject stale reports, deduplicate repeated events, and prevent review-bot loops.
- Enforce the model and budget you select. Close an Issue as completed only when you enabled that policy and every required criterion has fresh supporting evidence.

This repository distributes instructions, references, and templates. The skill directs an agent to implement or integrate the actual workflow and provider adapter in each target repository. Installing it alone does not activate GitHub Actions, create credentials, or deploy a universal reviewer.

## Install in Codex

### Install with a prompt

In Codex, invoke its skill installer:

```text
Use $skill-installer to install the github-issue-acceptance skill
from https://github.com/ZS912719/ai-check-issue,
at repository path skills/github-issue-acceptance.
Use Git ref v0.1.0 for the published version.
Preserve the complete skill directory, including references and assets.
If that skill is already installed, ask before replacing it.
```

### Install from the command line

You need Git and a local Codex installation. These commands use Codex's documented user-level skill directory, `~/.agents/skills`. A project-scoped installation can instead use `.agents/skills` inside the target project. See the [Codex skill documentation](https://developers.openai.com/codex/skills/).

**macOS / Linux / Git Bash**

```bash
git clone --branch v0.1.0 --single-branch https://github.com/ZS912719/ai-check-issue.git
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
git clone --branch v0.1.0 --single-branch https://github.com/ZS912719/ai-check-issue.git
if ($LASTEXITCODE -ne 0) { throw 'Clone failed.' }
$skillDestination = Join-Path $HOME '.agents/skills/github-issue-acceptance'
if (Test-Path -LiteralPath $skillDestination) {
    throw 'Skill already exists; review it before replacing it.'
}
New-Item -ItemType Directory -Force (Split-Path -Parent $skillDestination) | Out-Null
Copy-Item -LiteralPath 'ai-check-issue/skills/github-issue-acceptance' -Destination $skillDestination -Recurse
```

If your Codex distribution uses a different managed skill location, use its bundled installer or configured skill directory. Keep only the intended copy available to avoid duplicate skill entries.

For archive installation, download [github-issue-acceptance-v0.1.0.zip](https://github.com/ZS912719/ai-check-issue/releases/download/v0.1.0/github-issue-acceptance-v0.1.0.zip), verify it against [the SHA-256 checksum](https://github.com/ZS912719/ai-check-issue/releases/download/v0.1.0/github-issue-acceptance-v0.1.0.zip.sha256), and extract the complete `github-issue-acceptance` folder into your skill directory. The archive has the same skill files as `skills/github-issue-acceptance` at tag `v0.1.0`.

The [source-tree ZIP](dist/github-issue-acceptance.zip) and [checksum](dist/github-issue-acceptance.zip.sha256) are also available. Prefer the tagged release when you need a reproducible installation; `main` may change after a release.

## Invoke the skill

Open the project you want to configure and send:

```text
Use $github-issue-acceptance to set up an Issue acceptance re-review
pipeline for the GitHub repository tracked by this project.
First ask me about repository scope, model, budget, test authorization,
automatic comments, and whether accepted Issues should close automatically.
Follow this repository's contribution and branch-protection rules.
```

For a specific repository, include `owner/repository` explicitly. The setup agent should confirm:

| Decision | Who supplies it |
| --- | --- |
| Repository, eligible Issues, authorized actors, and triggering updates | You |
| Provider, model, endpoint, secret names, and repository-data sharing permission | You |
| Per-review and aggregate budget, accounting period, call limits, and retries | You |
| Allowed tests and their execution capabilities | The Issue's approved test plan |
| Automatic comments and automatic closure after a fully evidenced pass | You |
| Authorized fixture Issue and live smoke-test boundary | You and its Issue test plan |

Use GitHub's secret settings for credential values. The skill does not ask you to paste secrets into a prompt or commit them.

An agent should continue through implementation and authorized deployment after these choices are settled. If a default-branch merge, credential, or permission is still missing, it must report the setup as pending activation and identify the remaining action.

## Issue writing conventions

The package includes:

- [An Issue form](skills/github-issue-acceptance/assets/acceptance-issue.yml) for one responsibility, explicit scope, numbered acceptance criteria, exceptions, delivery revisions, ownership, and an authorized test plan.
- [A review-request comment template](skills/github-issue-acceptance/assets/review-request.md) linking exact base/head SHAs and the prior finding IDs addressed.
- [A review-report template](skills/github-issue-acceptance/assets/review-report.md) for revision-bound findings, checks actually performed, and evidence limitations.
- [The full Issue contract](skills/github-issue-acceptance/references/issue-contract.md), including test-plan approval and closure requirements.

Use stable identifiers such as `AC-1` for acceptance criteria and retain finding IDs between review rounds. Every validation scenario states both what it proves and what it does not prove. Test plans specify permitted commands, setup steps, environments, timeouts, network access, secret names, paid calls, and required evidence.

A comment containing a command is not sufficient authorization to execute it. A missing test plan does not permit the agent to choose a larger test suite. An explicitly empty test plan does not mean tests passed. Required physical-device, provider, or permission evidence cannot be inferred from local mocks.

## How the deployed workflow is organized

```mermaid
flowchart LR
    U[Issue or follow-up update] --> C[Collect discussion and exact revisions]
    C --> T[Run Issue-authorized tests]
    T --> R[Review with the selected model and budget]
    R --> V[Validate evidence and recheck freshness]
    V --> P[Publish acceptance findings]
    P --> G{Auto-close enabled and all criteria met?}
    G -->|Yes| X[Close as completed]
    G -->|No| O[Leave open]
```

The setup agent separates trusted collection, candidate-code testing, model review, and publication. Candidate code receives neither publisher credentials nor model secrets. The model proposes findings; deterministic policy controls publication and closure.

Issue comments and Issue-body changes use separate GitHub events. Relevant workflows must be active on the default branch. The agent also resolves how PR pushes request a new Issue review, whether updates are coalesced, and how duplicate or uncertain publications are reconciled. See [workflow design](skills/github-issue-acceptance/references/workflow-design.md).

The skill is provider-neutral and uses the target project's existing components where suitable. It does not impose a new runtime SDK or model. Actual workflow dependencies are selected and documented during setup.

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
