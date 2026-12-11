# AI assistance log

## Skill publication

### Reproducible request

Publish the existing github-issue-acceptance skill to ZS912719/ai-check-issue. Include an installable source directory and a ZIP package. Set a repository description that directly explains what the skill enables. Add a README covering capabilities, Codex installation by prompt or command, invocation, and suggested installation in other harnesses. Write all published content and commit messages in English.

### Approach

Inspect the remote repository, existing license, Issues, and open PRs before editing. Preserve the existing MIT license. Package the complete skill under skills/github-issue-acceptance, translate the Codex display name into English, and include the license in the installable folder. Document user-selected model/budget and closure policy, Issue-authorized tests, revision-bound review, and actual deployment requirements. Use current official harness documentation for installation guidance.

### Results and validation scope

The source skill, README, templates, references, ZIP archive, and SHA-256 checksum form the publication. Packaging validation checks skill metadata, YAML, internal links, English-only text, archive content, and matching file hashes. Remote availability and a temporary-directory installation are checked separately at handoff.

This task publishes a reusable setup skill. It does not deploy an acceptance-review workflow to a target project, choose a provider or budget, call a paid model, or demonstrate live automatic Issue closure. Other-harness installation guidance is documented rather than claimed as end-to-end tested.

## Initial versioned release

### Reproducible request

Create and publish a version and package for the existing skill. Keep the release, package metadata, documentation and release notes in English.

### Approach and release contents

Confirm that the remote repository has no existing versions and that local main matches remote main. Use v0.1.0 for the initial release. Add version 0.1.0 to the skill metadata, rebuild the source-tree ZIP, and prepare matching versioned ZIP/checksum assets for GitHub Releases. Pin README installation examples to the release tag. Preserve the MIT license in the nine-file skill package.

### Verification scope

Validate the skill metadata, YAML, internal links, package version, file hashes, ZIP safety and exact source/archive equivalence before tagging. Check published assets and a temporary-directory installation from the tag at handoff. This release distributes the setup skill; it does not claim live target-project workflow deployment, provider calls, or automatic Issue closure.

## Issue review boundary refinement (0.2.0)

### Reproducible request

Update the skill package to prescribe Issue review boundaries: review all Issues and follow-up comments (including Open+Closed duplicate detection with canonical-URL comment and GitHub duplicate closure, plus Issue-quality triage), verify related commits against acceptance criteria, post AC-bound actionable remediation guidance without modifying repository code, gate paid reviews on authorized collaborators/maintainers, default-approve sending code diffs, Issue bodies, and comments to the user-specified model provider, update documentation, rebuild the dist archive/checksum, and bump metadata version to 0.2.0.

### Approach and updated contents

Keep the published v0.1.0 Release links intact in README.md while documenting the 0.2.0 source-tree and dist archive updates. Update SKILL.md, agents/openai.yaml, references/issue-contract.md, references/workflow-design.md, references/verification.md, assets/review-report.md, assets/review-request.md, README.md, .gitignore, and docs/prompts/2026-12-08-define-issue-review-boundaries.md in English, and rebuild dist/github-issue-acceptance.zip and its SHA-256 checksum.

### Verification scope

Validate YAML syntax, metadata version 0.2.0, relative Markdown links, absence of CJK characters or machine-specific absolute paths in committed files, exact 9-file ZIP equivalence with SHA-256 verification, and gitignore handling of local progress logs. This update modifies and packages the reusable skill instructions and templates; it does not deploy or smoke-test a live workflow against a target repository.

## Prompt-injection defense and strict output-scope hardening (0.2.0)

### Reproducible request

Audit the 0.2.0 skill package for untrusted-data handling, prompt-injection defense, and output-scope enforcement, then harden it so all Issue-derived and candidate-derived inputs (including authorized collaborators' Issues/comments and Open+Closed history) are treated as strictly untrusted data, project-unrelated/chatbot replies are strictly forbidden, purely off-topic or pure prompt-injection inputs are silently skipped on GitHub (logged only to Actions), and model output uses strict JSON + trusted-template rendering with fail-closed deterministic guardrails.

### Approach and updated contents

Updated SKILL.md, agents/openai.yaml, references/issue-contract.md, references/workflow-design.md, references/verification.md, assets/review-report.md, README.md, and docs/prompts/2026-12-08-harden-prompt-injection-and-scope.md in English (retaining unreleased metadata version 0.2.0), and rebuilt dist/github-issue-acceptance.zip and its SHA-256 checksum.

### Verification scope

Validate YAML syntax, metadata version 0.2.0, relative Markdown links, absence of CJK characters or machine-specific absolute paths in committed files, and exact 9-file ZIP equivalence with SHA-256 verification. This hardening updates the skill instructions and verification specification; it does not claim an end-to-end adversarial red-team test against a live deployed repository.

## Residual prompt-injection hardening (0.2.0)

### Reproducible request

Address five residual prompt-injection risks identified during security audit while retaining unreleased metadata version 0.2.0: remove automatic duplicate Issue closure (comment verified canonical Issue URLs and leave open for human closure), block Markdown table breakout/images/reference-autolink URLs/line-leading bot slash commands/GitHub closing keywords with strict field caps, disallow silent `out_of_scope` skipping when commits/PRs/`AC-*`/test-plan artifacts exist (downgrading to `rejected_output`), mandate per-run randomized nonce delimiters across all untrusted fields, and require purely static external-contributor notices.

### Approach and updated contents

Updated SKILL.md, agents/openai.yaml, references/issue-contract.md, references/workflow-design.md, references/verification.md, assets/review-report.md, README.md, and docs/prompts/2026-12-08-harden-residual-injection-defenses.md in English, and rebuilt dist/github-issue-acceptance.zip and its SHA-256 checksum.

### Verification scope

Validate YAML syntax, metadata version 0.2.0, relative Markdown links, absence of CJK characters or machine-specific absolute paths, removal of stale automatic duplicate-closure wording, and exact 9-file ZIP equivalence with SHA-256 verification. This update refines skill specifications and packaging; live deployment and adversarial execution remain target-repository responsibilities.

## Release v0.2.0

### Reproducible request

Push the accumulated 0.2.0 changes to the remote repository and publish GitHub release v0.2.0.

### Approach and release contents

Update README.md installation and download links to reference tag v0.2.0 and its versioned release assets, verify all packaging and hygiene checks, create annotated tag v0.2.0 on main, push main and v0.2.0 to origin, publish the v0.2.0 GitHub Release with versioned ZIP and SHA-256 assets, and synchronize the repository description.

### Verification scope

Validate metadata version 0.2.0, YAML, relative Markdown links, CJK/path hygiene, exact 9-file ZIP equivalence, remote ref alignment, downloaded release asset SHA-256 match, and updated repository description. Live target-repository workflow deployment and provider execution remain target-project verification duties.

## Security specification fixes for Issues #1, #2, and #3 (0.2.0)

### Reproducible request

Resolve open repository security specification Issues `#1`, `#2`, and `#3` sequentially while retaining skill metadata version `0.2.0` (no new Git tag or GitHub Release) and keeping all Issues open for human maintainer confirmation:
1. Issue `#1` (`security: bind automatic closure approval to acceptance criteria`): require verified maintainer approval bound to both `criteria_digest` and `test_plan_digest` before automatic `completed` closure, invalidate closure approval on criteria edits even when the test plan is unchanged while continuing permitted triage/reporting, and reject ordinary authorized comments, self-written approval text, or model verdicts as substitutes.
2. Issue `#2` (`security: require verified bot identity before trusting review markers`): require verified configured review publisher App/bot identity from trusted GitHub identity metadata together with `<!-- issue-acceptance-review:... -->` markers before loop suppression, prior-report recognition, deduplication, task-fingerprint exclusion, or summary-mode updates, while preserving explicitly authorized implementation-bot triggers.
3. Issue `#3` (`security: define cache isolation for untrusted candidate test jobs`): prevent untrusted candidate test execution from writing shared GitHub Actions caches restored by trusted/privileged workflows using platform-enforced cache-access controls (`cache-mode: none` default) across normal events, `workflow_dispatch` manual recovery, reusable `workflow_call` workflows, and reused `setup-*` actions' automatic caching, failing closed or requiring an isolated alternative where platform controls are unsupported.

### Approach and updated contents

Applied three single-responsibility commits across `skills/github-issue-acceptance/` (`SKILL.md`, `references/issue-contract.md`, `references/workflow-design.md`, `references/verification.md`, `assets/acceptance-issue.yml`, `assets/review-request.md`, and `assets/review-report.md`), rebuilt `dist/github-issue-acceptance.zip` and `dist/github-issue-acceptance.zip.sha256`, and updated `README.md`, `AI_LOG.md`, and `docs/prompts/2026-12-08-fix-security-issues-1-2-3.md` in English.

### Verification scope

Validate YAML syntax, metadata version `0.2.0`, relative Markdown links, absence of CJK characters or machine-specific absolute paths in committed files, exact 9-file ZIP content equivalence, and SHA-256 checksum match. Local static checks verify specification consistency and packaging; they do not execute paid model calls, candidate test code, live GitHub event delivery, hosted cache-poisoning demonstrations, or target-repository enforcement.

## Milestone v0.3.0 specifications, verification, and packaging (0.3.0)

### Reproducible request

Advance the `v0.3.0` milestone sequentially across Issues `#4` through `#8` with single-responsibility Conventional Commits while preserving the 3 prior local logo commits on `main`, without creating a `v0.3.0` Git tag or publishing a GitHub Release, and keeping all Issues open for human review:
1. Issue `#4` (`feat(governance)`): require deterministic operator `admin` permission verification and fail-closed additive `main` branch protection before any remote deployment mutations, strictly separating setup-time `admin` authority from runtime least-privilege workflow tokens.
2. Issue `#5` (`feat(triage)`): collect all Open Milestones (titles and descriptions) in randomized nonce envelopes, skip rejection cleanly when zero Open Milestones exist, exempt Issues already assigned to a Milestone by a maintainer, support explicit user opt-in for `not_planned` off-roadmap closure, and fail closed on API errors, truncation, drift, or `rejected_output`.
3. Issue `#6` (`feat(pr-gate)`): add a fail-closed PR duplicate-functionality merge gate comparing `base_sha..head_sha` diffs against Open PRs, configurable recently merged PRs, and Open/Closed Issues, enforcing verified same-repo citations, fork PR secret isolation (forbidding `pull_request_target` code checkout), a named Required Status Check, and a dedicated `assets/pr-gate-report.md` template.
4. Issue `#7` (`test(v0.3.0)`): add behavioral and authoring self-check verification cases in `references/verification.md` for `#4`–`#6`, explicitly separating what is proved from what is not proved.
5. Issue `#8` (`chore(release)`): bump `SKILL.md` `metadata.version` to `0.3.0`, update `agents/openai.yaml`, `README.md`, and `AI_LOG.md`, rebuild and checksum-verify the 10-file `dist/github-issue-acceptance.zip` archive, synchronize the GitHub repository description, and record prompt history.

### Approach and updated contents

Updated `skills/github-issue-acceptance/` (`SKILL.md`, `agents/openai.yaml`, `references/issue-contract.md`, `references/workflow-design.md`, `references/verification.md`, `assets/review-report.md`, and new `assets/pr-gate-report.md`), updated `README.md` (strictly relative paths) and `AI_LOG.md`, rebuilt `dist/github-issue-acceptance.zip` and `dist/github-issue-acceptance.zip.sha256` (10 files), and recorded the task prompt in `docs/prompts/2026-12-10-advance-v0-3-0-milestone.md`.

### Verification scope

Validate YAML structure/syntax across `SKILL.md` frontmatter, `agents/openai.yaml`, `assets/acceptance-issue.yml`, `assets/review-request.md`, and `references/issue-contract.md` using an offline pure-Python YAML subset validator (since `PyYAML` is not installed locally, full third-party YAML 1.2 parser validation was not run); verify `metadata.version == "0.3.0"`; verify all internal relative Markdown links; verify zero CJK characters and zero machine-specific absolute paths in committed files; and verify exact 10-file ZIP equivalence and SHA-256 checksum match. Offline validation does not prove live GitHub Branch Protection / Rulesets API execution, live workflow activation on a target `main` branch, live LLM semantic accuracy, or paid provider execution.

## Milestone v0.3.0 acceptance review

### Reproducible request

Accept milestone v0.3.0. Run acceptance checks, publish review comments, and close passing Issues. Existing-credential free integration checks are permitted; confirm before paid calls; report defects without fixing them.

### Result

Reviewed main at 0ebd537d394660cbb034de96be68d75da61bdfbf against live milestone Issues #4-#8. Specification review passes #4-#7. Ten baseline packaging checks pass, including full PyYAML 6.0.3 parsing (YAML 1.1, not a YAML 1.2 conformance claim), ten-file byte-exact ZIP equivalence and SHA-256. An additional Codex metadata check fails: agents/openai.yaml short_description has 87 characters versus the documented 25-64 range (F-030-001, #8 AC-4). No implementation fix, paid call, runtime workflow activation, tag or Release was performed. See docs/audits/2026-12-10-v0.3.0-acceptance.md for AC evidence, reproduction and limitations. Remote publication outcomes are recorded after API verification.

Published five revision-bound acceptance comments; GitHub confirmed #4-#7 CLOSED and #8 OPEN. Milestone v0.3.0 remains OPEN (4 closed, 1 open). Report/log updates remain local and uncommitted.

## Issue #8 metadata fix and v0.3.0 recheck

### Reproducible request

Fix #8's description length issue, rebuild the package and rerun acceptance. Once it passes, close #8 and milestone v0.3.0.

### Changes and observed result

Shortened only interface.short_description in agents/openai.yaml from 87 to 60 characters: Repository governance, Issue review, and PR duplicate gating. Rebuilt the ten-file ZIP and checksum, documented the Codex metadata check in README.md, and extended the audit report with the recheck. All 13 offline checks passed, including the skill-creator quick validator, PyYAML 6.0.3 parsing, 25-64 character metadata bound, byte-exact archive/source equivalence and SHA-256 483d440521e8ab315d7008b5ed0471274adf80843754fbb7348e2baae8f00aef. The version remains 0.3.0. No live workflow deployment, paid provider test, Git tag or Release is performed. Remote closure will be verified after pushing the fix and publishing the exact revision-bound acceptance evidence.

Remote result: fix f0a4d25a770371d5bd79edd5130d03ba8ea69a85 was pushed and its three delivery files matched local validated bytes. Posted passing recheck comment https://github.com/ZS912719/ai-check-issue/issues/8#issuecomment-7603249341 and confirmed #8 CLOSED as completed. GitHub confirmed milestone v0.3.0 CLOSED, five closed Issues and zero open Issues. No tag or Release was published.

## Milestone v0.4.0 implementation and packaging (#9-#16)

### Reproducible request

Advance all eight open Issues (#9-#16) in milestone `v0.4.0` sequentially on `main` via single-responsibility Conventional Commits without creating a `v0.4.0` tag or publishing a GitHub Release, keeping all Issues open for human review and closure:

- `#9` (`feat(provider)`): Default unspecified model selection to `deepseek`/`deepseek-flash` (`https://api.deepseek.com/chat/completions`, `DEEPSEEK_API_KEY`, Thinking Mode enabled, `max_output_tokens: 8192`) while preserving explicit override and mandatory user confirmation for budgets and closure; require API Model ID verification, outer ```` ```json ```` fence stripping, redacted HTTP 4xx/5xx diagnostics, and `finish_reason`/`completion_tokens` logging.
- `#10` (`fix(actions)`): Standardize HTTP 403 `author_association` + `workflow_dispatch` collaborator fallback preserving `contents: read` (keeping `NONE`/`CONTRIBUTOR` and unverified bots blocked), empty `vars.*` fallback to `config.json`, merged PR `merge_commit_sha` acceptance, and Node 24-compatible actions.
- `#11` (`fix(review)`): Scan full raw model strings for prohibited patterns and grounded references before soft-clamping benign verbose prose (`800`/`500`/`300` chars, with no hard rejection cap on clean verbose prose per maintainer decision while keeping all security/grounding violations fail-closed as `rejected_output`), and filter verified-publisher halted placeholder comments (`unavailable`, `rejected_output`, `budget_exhausted`, `stale`) out of model history.
- `#12` (`feat(ux)`): Add deterministic copy-ready non-self-authorizing `approve-acceptance: criteria_digest=... test_plan_digest=...` snippet to `assets/review-report.md` when approval is pending/invalidated, curated onboarding presets (*Low-Budget Observation*, *Team Standard*, *Strict Public OSS*), metadata-only / `workflow_run` PR-push guidance (forbidding `pull_request_target` code checkout), and `silent_wait` maintainer endorsement guidance.
- `#13` (`fix(budget)`): Classify `non_billed` vs. `potentially_billed` outcomes in `review-result` metadata and step outputs/annotations while failing closed conservatively on missing or ambiguous prior run data.
- `#14` (`feat(distribution)`): Document SHA-pinned Reusable Workflow distribution alongside standalone fallback, and implement `.github/workflows/issue-acceptance-reusable.yml`, pure-stdlib `engine/issue_acceptance/`, and `tests/test_reusable_engine.py`.
- `#15` (`test(v0.4.0)`): Add behavioral and authoring self-check verification cases for `#9`–`#14` to `references/verification.md`.
- `#16` (`chore(release)`): Bump `SKILL.md` `metadata.version` to `0.4.0`, update `agents/openai.yaml`, `README.md`, and `AI_LOG.md`, and rebuild the 10-file `dist/github-issue-acceptance.zip` archive and `.sha256`.

### Changes and verified offline result

Implemented `#9` (`ef8331f`), `#10` (`adb949e`), `#11` (`e75f7b8`), `#12` (`c977c61`), `#13` (`dd01652`), `#14` (`c1cdc77`), and `#15` (`aa0e79a`), then bumped `SKILL.md` to `0.4.0`, updated `agents/openai.yaml` (`short_description` remains 60 characters), updated `README.md` with relative links only (keeping published release links on `v0.2.0`), and rebuilt the 10-file `dist/github-issue-acceptance.zip` (`3855e133cb74606ece5f92d3944b9635cd659c8a57dea7207cd974562659893b`).

Offline verification (`python -m unittest discover -s tests -v` and `.local/verify-v0.4.0.py` using PyYAML 6.0.3, `quick_validate.py`, relative link checks, English-only/no-machine-path hygiene checks, and byte-exact ZIP/SHA-256 verification) proves internal consistency, YAML validity, metadata compliance, and offline mocked engine behavior. It does not prove live DeepSeek API authentication/billing, live GitHub Actions runner or multi-role org behavior, or OS/container isolation beyond trusted test registries and `cache-mode: none`.

## Milestone v0.4.0 acceptance (2026-12-11)

### Reproducible request

Accept milestone v0.4.0 using offline tests and static review. Publish acceptance comments, close passing Issues, and close the milestone only if all pass. Record defects without fixes. Use the previously recorded maintainer decision to soft-clamp safe verbose prose without a hard ceiling, and flag stale #11/#15 Issue wording.

### Observed result

Reviewed f83563220f8aba5e20338113a4f9b58331524e18, matching live main. Existing 7 unit tests and 13 packaging checks pass. Two additional mocked budget-admission cases reproduce F-040-001: run/job pagination is incomplete and an extra provider call can be admitted. #13 requires changes; #9-#12 and #14-#16 pass their stated specification/template/package scope. Milestone remains open. See docs/audits/2026-12-11-v0.4.0-acceptance.md for reproduction, harness corrections and evidence limits. No implementation fix, paid call, live deployment, tag, Release, commit or push. Publication outcomes follow after API confirmation.

Published eight revision-bound acceptance comments. GitHub API confirmed #9-#12 and #14-#16 CLOSED as completed; #13 OPEN with F-040-001 (https://github.com/ZS912719/ai-check-issue/issues/13#issuecomment-7604013410). Milestone v0.4.0 remains OPEN (seven closed, one open). Report/log changes are local and uncommitted. Final git diff --check passed.

## Issue #13 re-acceptance (2026-12-11)

### Reproducible request

Re-accept Issue #13. Reuse the established offline/static review boundary: publish the result, close only on full pass, record defects without fixes, and close v0.4.0 only after all Issues pass.

### Result

Reviewed 63bec85630e477b3906dc6ce43160daa19f289da, matching live main; pagination fix 8fbcee3 addresses F-040-001. All 12 unit tests and 13 packaging checks pass. Two additional mocked probes reproduce F-040-002: missing run timestamp or missing review execution state/start time is skipped and admits another provider call with a one-call cap. #13 and v0.4.0 remain open. No implementation fix, paid call, deployment, commit, push, tag or Release. Reproduction and limits are appended to docs/audits/2026-12-11-v0.4.0-acceptance.md.

Verified publication: https://github.com/ZS912719/ai-check-issue/issues/13#issuecomment-7604569009. GitHub API confirms #13 OPEN and milestone v0.4.0 OPEN (seven closed, one open). Report/log updates remain local and uncommitted. Final diff whitespace check passes.

## Fix F-040-002: ambiguous daily ledger metadata (2026-12-11)

### Reproducible request

Fix the reported Issue #13 metadata-accounting defect. After offline verification, commit and push directly to main; close #13 and milestone v0.4.0 on success. Existing Issue assignment remains ZS912719. Full reproducible prompt: docs/prompts/2026-12-11-fix-issue-13-ledger-metadata.md.

### Changes

Validate accounting-critical run/job IDs, run dates, job names, review status/conclusion, and supplied start timestamps. Ambiguous records raise BudgetLedgerError and stop provider admission; valid timezone-aware run dates are converted to UTC before day comparison. Preserve non_billed, current-run, skipped, and verified not-started exclusions. Added three regression methods covering malformed records and positive admission controls. Updated README behavior documentation. No skill-package bytes or dist artifacts change.

### Verification

Before the fix, the three new regression methods produced 20 failed subtests and two errors, reproducing silent exclusions and invalid-ID handling; the initial positive UTC-boundary control also exposed string-prefix date comparison. The first fixed suite run passed all 15 methods. Additional malformed-type and timestamp-overflow cases were added before final verification. Final results and remote publication follow below. All provider invocations in tests are mocked; no live billing, deployment, tag or Release is performed.

Final offline result: all 15 unittest methods pass, including 28 malformed-record subcases and eight valid-state controls in the three new methods. All 13 packaging checks pass with unchanged ZIP checksum; git diff --check passes. Both recorded findings are fixed at the agreed offline scope. Remote revision-bound publication and closure will be verified after pushing the fix.

Verified remote delivery: fix b0264973e70d83a2bdf33aa28f17d4ed4f37735a pushed to main and matched GitHub API. Passing review https://github.com/ZS912719/ai-check-issue/issues/13#issuecomment-7604742303 published. GitHub confirmed #13 CLOSED as completed and milestone v0.4.0 CLOSED (eight closed, zero open). No tag or Release. Documentation-only final outcome records follow the tested fix without changing engine/test bytes.
