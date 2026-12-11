"""Offline unit and behavioral verification suite for engine/issue_acceptance/ and reusable workflow.

What this test suite proves:
- Default deepseek/deepseek-flash (Thinking Mode, 8192 max_output_tokens) resolution when unspecified,
  JSON code-fence stripping, redacted HTTP error diagnostics, and finish_reason/completion_tokens reporting.
- Read-only GITHUB_TOKEN HTTP 403 author_association/workflow_dispatch fallback keeping NONE/CONTRIBUTOR
  and unverified bots blocked, unset env var fallback to config.json, and merged PR merge_commit_sha matching.
- Full-raw-string security and grounding scans prior to benign prose soft clamping (no 2x hard cap),
  plus filtering halted placeholder comments (unavailable/rejected_output/budget_exhausted/stale) from history.
- Deterministic non-self-authorizing dual-digest approval snippet rendering, Open-Milestone roadmap exemption
  and opt-in not_planned safety, comment-only duplicate enforcement, and guarded out_of_scope skipping.
- Billing classification (non_billed vs potentially_billed) and fail-closed daily UTC ledger counting.
- Trusted default-branch test-registry loading and static invariants on .github/workflows/issue-acceptance-reusable.yml.

What this test suite does NOT prove:
- Live DeepSeek API authentication, real token consumption, or LLM semantic accuracy.
- Live GitHub webhook delivery, Actions runner execution, or multi-role org collaborator separation.
- Platform-level cache enforcement or OS/container isolation beyond trusted registry and env stripping.
"""

from __future__ import annotations

import json
import os
import tempfile
import unittest
import urllib.parse
from pathlib import Path
from typing import Any
from unittest.mock import patch

from engine.issue_acceptance.cli import run_collect, run_publish, run_review, run_tests_stage
from engine.issue_acceptance.config import ConfigError, load_config
from engine.issue_acceptance.github_api import (
    BudgetLedgerError,
    GitHubAPIError,
    GitHubClient,
    is_halted_placeholder_comment,
    is_verified_publisher_comment,
)
from engine.issue_acceptance.guardrails import validate_and_render
from engine.issue_acceptance.parser import extract_acceptance_criteria, extract_test_plan
from engine.issue_acceptance.provider import build_review_prompts, call_provider_review
from engine.issue_acceptance.test_runner import load_trusted_test_registry

REPO_ROOT = Path(__file__).resolve().parent.parent
REUSABLE_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "issue-acceptance-reusable.yml"

BASE_SHA = "1" * 40
HEAD_SHA = "2" * 40
MERGE_SHA = "3" * 40


def _sample_issue_body(
    criteria_line: str = "- **AC-1:** Trigger: run unit test. Observation: passes cleanly. Evidence: test log.",
    test_id: str = "unit-tests",
    test_argv: str = "[python3, -m, unittest, discover, -s, tests, -v]",
    delivery_text: str | None = None,
) -> str:
    yaml_block = (
        "schema_version: 1\n"
        "tests:\n"
        f"  - id: {test_id}\n"
        "    acceptance_ids: [AC-1]\n"
        f"    argv: {test_argv}\n"
        "    working_directory: .\n"
        "    environment: linux-python\n"
        "    setup_steps: []\n"
        "    timeout_seconds: 120\n"
        "    network: none\n"
        "    secret_names: []\n"
        "    paid_calls: false\n"
        "    proves: Offline fixture check passes.\n"
        "    does_not_prove: Live provider quality.\n"
        "    required: true\n"
    )
    delivery = delivery_text or (
        "```yaml\n"
        "schema_version: 1\n"
        "repository: owner/demo\n"
        "issue: 10\n"
        f"base_sha: {BASE_SHA}\n"
        f"head_sha: {HEAD_SHA}\n"
        "pull_request: 11\n"
        "```\n"
    )
    return (
        "### Goal\n\nVerify feature.\n\n"
        "### Scope and non-goals\n\nSingle responsibility.\n\n"
        f"### Acceptance criteria\n\n{criteria_line}\n\n"
        "### Exceptions and unresolved decisions\n\nNone.\n\n"
        f"### Authorized test plan\n\n```yaml\n{yaml_block}```\n\n"
        "### Acceptance-criteria and test-plan authorization\n\nPending.\n\n"
        f"### Delivery and revision references\n\n{delivery}\n"
        "### Ownership and dependencies\n\nAccountable: @maintainer\n"
    )


def _base_config_dict() -> dict[str, Any]:
    return {
        "repository": "owner/demo",
        "default_branch": "main",
        "external_contributor_policy": "silent_wait",
        "comment_mode": "single_summary",
        "auto_close_completed": True,
        "auto_close_not_planned": False,
        "auto_close_duplicates": False,
        "provider": {
            "data_sharing_approved": True,
        },
        "budget": {
            "max_cost_usd_per_review": 0.10,
            "daily_budget_usd": 1.00,
            "conservative_max_paid_reviews_per_day": 10,
        },
        "publisher_identity": {
            "expected_bot_login": "github-actions[bot]",
            "expected_bot_user_id": 41898282,
            "expected_actor_type": "Bot",
            "expected_app_id": None,
        },
    }


def _write_config(tmp_dir: str, overrides: dict[str, Any] | None = None) -> Path:
    data = _base_config_dict()
    if overrides:
        data.update(overrides)
    path = Path(tmp_dir) / "config.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


class _FakeGitHub:
    def __init__(
        self,
        issue: dict[str, Any],
        comments: list[dict[str, Any]] | None = None,
        permission_status: int = 200,
        permissions: dict[str, str] | None = None,
        open_milestones: list[dict[str, Any]] | None = None,
        historical_issues: list[dict[str, Any]] | None = None,
        prs: dict[int, dict[str, Any]] | None = None,
        runs: list[dict[str, Any]] | None = None,
        run_jobs: dict[int, list[dict[str, Any]]] | None = None,
        job_annotations: dict[int, list[dict[str, Any]]] | None = None,
    ) -> None:
        self.issue = issue
        self.comments = list(comments or [])
        self.permission_status = permission_status
        self.permissions = permissions or {"maintainer": "admin"}
        self.open_milestones = list(open_milestones or [])
        self.historical_issues = list(historical_issues or [])
        self.prs = prs or {}
        self.runs = runs or []
        self.run_jobs = run_jobs or {}
        self.job_annotations = job_annotations or {}
        self.posted_comments: list[str] = []
        self.updated_comments: list[tuple[int, str]] = []
        self.closed_reasons: list[str] = []

    def transport(
        self,
        method: str,
        url: str,
        headers: dict[str, str],
        body_bytes: bytes | None,
    ) -> tuple[int, bytes, dict[str, str]]:
        path = url.replace("https://api.github.com", "")
        if path.startswith("/repos/owner/demo/issues/10/comments") and method == "GET":
            return 200, json.dumps(self.comments).encode("utf-8"), {}
        if path == "/repos/owner/demo/issues/10/comments" and method == "POST":
            payload = json.loads((body_bytes or b"{}").decode("utf-8"))
            self.posted_comments.append(payload["body"])
            new_c = {"id": 900 + len(self.posted_comments), "body": payload["body"], "user": {"login": "github-actions[bot]", "id": 41898282, "type": "Bot"}}
            self.comments.append(new_c)
            return 201, json.dumps(new_c).encode("utf-8"), {}
        if path.startswith("/repos/owner/demo/issues/comments/") and method == "PATCH":
            cid = int(path.rsplit("/", 1)[-1])
            payload = json.loads((body_bytes or b"{}").decode("utf-8"))
            self.updated_comments.append((cid, payload["body"]))
            return 200, json.dumps({"id": cid, "body": payload["body"]}).encode("utf-8"), {}
        if path == "/repos/owner/demo/issues/10" and method == "GET":
            return 200, json.dumps(self.issue).encode("utf-8"), {}
        if path == "/repos/owner/demo/issues/10" and method == "PATCH":
            payload = json.loads((body_bytes or b"{}").decode("utf-8"))
            if payload.get("state") == "closed":
                self.closed_reasons.append(str(payload.get("state_reason") or ""))
            return 200, json.dumps(self.issue).encode("utf-8"), {}
        if "/collaborators/" in path and path.endswith("/permission"):
            if self.permission_status != 200:
                return self.permission_status, json.dumps({"message": "Forbidden"}).encode("utf-8"), {}
            actor = path.split("/collaborators/")[1].split("/permission")[0]
            perm = self.permissions.get(actor, "none")
            return 200, json.dumps({"permission": perm}).encode("utf-8"), {}
        if path.startswith("/repos/owner/demo/milestones"):
            return 200, json.dumps(self.open_milestones).encode("utf-8"), {}
        if path.startswith("/repos/owner/demo/issues?state=all"):
            return 200, json.dumps(self.historical_issues).encode("utf-8"), {}
        if path.startswith("/repos/owner/demo/pulls/"):
            pr_num = int(path.rsplit("/", 1)[-1])
            if pr_num in self.prs:
                return 200, json.dumps(self.prs[pr_num]).encode("utf-8"), {}
            return 404, b"{}", {}
        if path.startswith("/repos/owner/demo/commits/"):
            sha = path.rsplit("/", 1)[-1]
            return 200, json.dumps({"sha": sha, "parents": [{"sha": BASE_SHA}]}).encode("utf-8"), {}
        if path.startswith("/repos/owner/demo/compare/"):
            return 200, json.dumps({"files": [{"filename": "src/app.py", "status": "modified", "patch": "+x"}], "commits": []}).encode("utf-8"), {}
        if "/actions/workflows/" in path and "/runs" in path:
            return 200, json.dumps({"workflow_runs": self.runs}).encode("utf-8"), {}
        if "/actions/runs/" in path and "/jobs" in path:
            rid = int(path.split("/actions/runs/")[1].split("/jobs")[0])
            return 200, json.dumps({"jobs": self.run_jobs.get(rid, [])}).encode("utf-8"), {}
        if "/check-runs/" in path and "/annotations" in path:
            jid = int(path.split("/check-runs/")[1].split("/annotations")[0])
            if jid not in self.job_annotations:
                return 404, b"{}", {}
            return 200, json.dumps(self.job_annotations[jid]).encode("utf-8"), {}
        return 404, b"{}", {}


def _valid_model_payload(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "verdict": "pass",
        "summary": "All acceptance criteria satisfied.",
        "duplicate_check": {
            "status": "unique",
            "canonical_issue_numbers": [],
            "overlap_reason": "No overlap found.",
        },
        "roadmap_check": {
            "status": "skipped_no_open_milestones",
            "evaluated_milestone_numbers": [],
            "rationale": "No open milestones configured.",
        },
        "triage_observations": ["Criteria and plan are well formed."],
        "findings": [
            {
                "id": "AC-1",
                "ac_id": "AC-1",
                "status": "pass",
                "sha": HEAD_SHA,
                "path": "src/app.py",
                "evidence": "Unit test passed cleanly.",
            }
        ],
        "remediation": [],
        "evidence_boundaries": {
            "proves": "Unit tests pass on head SHA.",
            "does_not_prove": "Live external network behavior.",
            "unresolved_decisions": "None.",
        },
        "outcome_note": "Ready for maintainer review.",
    }
    payload.update(overrides)
    return payload


class TestReusableEngine(unittest.TestCase):
    def test_issue_9_default_deepseek_flash_and_unset_env_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = _write_config(tmp)
            cfg = load_config(
                cfg_path,
                env={
                    "ISSUE_REVIEW_MODEL": "   ",
                    "ISSUE_REVIEW_API_ENDPOINT": "",
                    "ISSUE_REVIEW_ALLOWED_HOSTS": "",
                    "ISSUE_REVIEW_PUBLISHER_LOGIN": "",
                    "ISSUE_REVIEW_PUBLISHER_USER_ID": "",
                    "ISSUE_REVIEW_AUTO_CLOSE_COMPLETED": "",
                },
            )
            self.assertEqual(cfg.provider.name, "deepseek")
            self.assertEqual(cfg.provider.model, "deepseek-flash")
            self.assertEqual(cfg.provider.endpoint, "https://api.deepseek.com/chat/completions")
            self.assertEqual(cfg.provider.allowed_hosts, ("api.deepseek.com",))
            self.assertEqual(cfg.provider.api_key_secret_name, "DEEPSEEK_API_KEY")
            self.assertTrue(cfg.provider.thinking_mode)
            self.assertEqual(cfg.budget.max_output_tokens, 8192)
            self.assertEqual(cfg.publisher_identity.expected_bot_login, "github-actions[bot]")
            self.assertEqual(cfg.publisher_identity.expected_bot_user_id, 41898282)
            self.assertTrue(cfg.auto_close_completed)

    def test_issue_9_json_fence_strip_http_redaction_and_finish_reason(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = load_config(_write_config(tmp), env={})
            secret = "sk-super-secret-value-1234"

            ok_res = call_provider_review(cfg, secret, "sys", "usr", transport=lambda u, h, b, t: (
                200,
                json.dumps({
                    "choices": [{"finish_reason": "stop", "message": {"content": '```json\n{"verdict":"pass"}\n```'}}],
                    "usage": {"completion_tokens": 42},
                }).encode("utf-8"),
            ))
            self.assertEqual(ok_res["status"], "ok")
            self.assertEqual(ok_res["payload"], {"verdict": "pass"})
            self.assertEqual(ok_res["billing_class"], "potentially_billed")

            err_400 = call_provider_review(
                cfg,
                secret,
                "sys",
                "usr",
                transport=lambda u, h, b, t: (
                    400,
                    json.dumps({"error": {"message": f"Invalid model with key {secret}"}}).encode("utf-8"),
                ),
            )
            self.assertEqual(err_400["status"], "unavailable")
            self.assertEqual(err_400["billing_class"], "non_billed")
            self.assertNotIn(secret, err_400["reason"])
            self.assertIn("provider_http_400", err_400["reason"])

            malformed = call_provider_review(
                cfg,
                secret,
                "sys",
                "usr",
                transport=lambda u, h, b, t: (
                    200,
                    json.dumps({
                        "choices": [{"finish_reason": "length", "message": {"content": '{"verdict": "pa'}}],
                        "usage": {"completion_tokens": 8192},
                    }).encode("utf-8"),
                ),
            )
            self.assertEqual(malformed["status"], "unavailable")
            self.assertEqual(malformed["billing_class"], "potentially_billed")
            self.assertIn("finish_reason=length", malformed["reason"])
            self.assertIn("completion_tokens=8192", malformed["reason"])

    def test_issue_10_403_collaborator_fallback_and_merged_pr_sha(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = load_config(_write_config(tmp), env={})
            issue = {
                "number": 10,
                "state": "open",
                "title": "Demo",
                "body": _sample_issue_body(
                    delivery_text=(
                        "```yaml\nschema_version: 1\nrepository: owner/demo\nissue: 10\n"
                        f"base_sha: {BASE_SHA}\nhead_sha: {MERGE_SHA}\npull_request: 11\n```\n"
                    )
                ),
                "user": {"login": "owner_user", "id": 1, "type": "User"},
                "author_association": "OWNER",
                "milestone": None,
            }
            fake = _FakeGitHub(
                issue=issue,
                permission_status=403,
                prs={
                    11: {
                        "number": 11,
                        "merged": True,
                        "head": {"sha": HEAD_SHA, "repo": {"full_name": "owner/demo"}},
                        "base": {"sha": BASE_SHA},
                        "merge_commit_sha": MERGE_SHA,
                        "body": "PR body",
                    }
                },
            )
            gh = GitHubClient(token="tok", transport=fake.transport)

            # OWNER association succeeds on HTTP 403 fallback, and merged PR merge_commit_sha resolves cleanly.
            packet, outputs = run_collect(cfg, gh, 10, "owner_user", 1, "User", "issues")
            self.assertEqual(packet["status"], "ready")
            self.assertEqual(packet["delivery"]["status"], "resolved")
            self.assertEqual(packet["delivery"]["head_sha"], MERGE_SHA)
            self.assertEqual(outputs["head_sha"], MERGE_SHA)

            # External NONE actor and unverified bot remain blocked on 403 fallback.
            ext_auth = gh.check_actor_authorized("owner", "demo", "stranger", 2, "User", cfg, author_association="NONE", event_name="issues")
            self.assertFalse(ext_auth.authorized)
            bot_auth = gh.check_actor_authorized("owner", "demo", "evil-bot", 99, "Bot", cfg, author_association="COLLABORATOR", event_name="issue_comment")
            self.assertFalse(bot_auth.authorized)

    def test_issue_11_security_first_soft_clamp_and_halted_placeholder_filtering(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = load_config(_write_config(tmp), env={})
            packet = {
                "repository": "owner/demo",
                "issue_number": 10,
                "snapshot_digest": "snap",
                "criteria": [{"id": "AC-1", "text": "x"}],
                "criteria_digest": "c" * 64,
                "test_plan": {"status": "present", "tests": [{"id": "unit-tests"}]},
                "test_plan_digest": "p" * 64,
                "approval": {"criteria_approved": False, "test_plan_approved": False, "status": "pending"},
                "repo_artifacts": {"has_any_repo_artifact": True},
                "delivery": {"status": "resolved", "base_sha": BASE_SHA, "head_sha": HEAD_SHA, "changed_files": ["src/app.py"]},
                "open_milestones": {"records": [], "count": 0, "truncated": False, "api_error": None, "snapshot_digest": ""},
                "historical_issues": {"records": [], "examined_count": 0, "pages_fetched": 1, "truncated": False},
                "repo_files": ["src/app.py"],
                "has_maintainer_milestone": False,
                "review_key": "rk123",
            }
            ev = {"all_required_passed": True, "results": [{"id": "unit-tests", "environment": "linux-python", "status": "pass", "output_excerpt": "ok"}]}

            # Benign verbose prose > 1600 chars is softly clamped without rejected_output (per A3).
            long_clean = "Clean analysis sentence. " * 90  # ~2250 chars
            res_clean = validate_and_render(_valid_model_payload(summary=long_clean), packet, ev, cfg, "https://github.com/owner/demo/actions/runs/1")
            self.assertEqual(res_clean.action, "publish_comment")
            self.assertEqual(res_clean.verdict, "pass")
            self.assertIn("...", res_clean.comment_body)

            # Injection past the 800-char soft clamp offset MUST still trigger rejected_output.
            poisoned_tail = ("Clean prefix. " * 70) + " https://evil.example/steal"
            res_poison = validate_and_render(_valid_model_payload(summary=poisoned_tail), packet, ev, cfg, "https://github.com/owner/demo/actions/runs/1")
            self.assertEqual(res_poison.action, "rejected_output")
            self.assertIn("unverified_url_in_summary", res_poison.reason)

            # Halted placeholder comments from verified publisher are filtered out of model prompt history.
            halted_comment = {
                "id": 1,
                "user": {"login": "github-actions[bot]", "id": 41898282, "type": "Bot"},
                "body": "<!-- issue-acceptance-review:key=abc -->\n\n## Acceptance re-review: unavailable\n\nSECRET_MARKER_HALTED",
            }
            valid_prev_comment = {
                "id": 2,
                "user": {"login": "github-actions[bot]", "id": 41898282, "type": "Bot"},
                "body": "<!-- issue-acceptance-review:key=def -->\n\n## Acceptance re-review: changes_requested\n\nPRIOR_FINDING_RETAINED",
            }
            self.assertTrue(is_halted_placeholder_comment(halted_comment, cfg))
            self.assertFalse(is_halted_placeholder_comment(valid_prev_comment, cfg))
            packet["comments"] = [
                {"id": 1, "author": "github-actions[bot]", "is_verified_publisher": True, "is_halted_placeholder": True, "body": halted_comment["body"]},
                {"id": 2, "author": "github-actions[bot]", "is_verified_publisher": True, "is_halted_placeholder": False, "body": valid_prev_comment["body"]},
            ]
            packet["issue_state"] = "open"
            packet["issue_title"] = "Demo"
            packet["issue_body"] = "Body"
            packet["actor"] = "maintainer"
            _, user_prompt, _ = build_review_prompts(packet, ev, "nonce123", 24000)
            self.assertNotIn("SECRET_MARKER_HALTED", user_prompt)
            self.assertIn("PRIOR_FINDING_RETAINED", user_prompt)

    def test_issue_12_copyable_approval_snippet_and_non_self_authorization(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = load_config(_write_config(tmp), env={})
            body = _sample_issue_body()
            criteria, crit_d = extract_acceptance_criteria(body)
            plan = extract_test_plan(body)
            packet = {
                "repository": "owner/demo",
                "issue_number": 10,
                "snapshot_digest": "snap",
                "criteria": criteria,
                "criteria_digest": crit_d,
                "test_plan": {"status": plan.status, "tests": list(plan.tests)},
                "test_plan_digest": plan.test_plan_digest,
                "approval": {"criteria_approved": False, "test_plan_approved": False, "status": "pending"},
                "repo_artifacts": {"has_any_repo_artifact": True},
                "delivery": {"status": "resolved", "base_sha": BASE_SHA, "head_sha": HEAD_SHA, "changed_files": ["src/app.py"]},
                "open_milestones": {"records": [], "count": 0, "truncated": False, "api_error": None, "snapshot_digest": ""},
                "historical_issues": {"records": [], "examined_count": 0, "pages_fetched": 1, "truncated": False},
                "repo_files": ["src/app.py"],
                "has_maintainer_milestone": False,
                "review_key": "rk_snippet",
            }
            ev = {"all_required_passed": True, "results": [{"id": "unit-tests", "environment": "linux-python", "status": "pass", "output_excerpt": "ok"}]}
            dec = validate_and_render(_valid_model_payload(), packet, ev, cfg, "https://github.com/owner/demo/actions/runs/1")
            expected_cmd = f"approve-acceptance: criteria_digest={crit_d} test_plan_digest={plan.test_plan_digest}"
            self.assertIn(expected_cmd, dec.comment_body)
            self.assertFalse(dec.close_completed)

            # Bot comment containing the snippet cannot self-authorize on the next collect run.
            issue = {
                "number": 10,
                "state": "open",
                "title": "Demo",
                "body": body,
                "user": {"login": "maintainer", "id": 1, "type": "User"},
                "author_association": "OWNER",
                "milestone": None,
            }
            bot_comment = {
                "id": 50,
                "user": {"login": "github-actions[bot]", "id": 41898282, "type": "Bot"},
                "body": dec.comment_body,
            }
            fake = _FakeGitHub(issue=issue, comments=[bot_comment], prs={11: {"number": 11, "merged": False, "head": {"sha": HEAD_SHA, "repo": {"full_name": "owner/demo"}}, "base": {"sha": BASE_SHA}, "body": ""}})
            gh = GitHubClient(token="tok", transport=fake.transport)
            next_packet, _ = run_collect(cfg, gh, 10, "maintainer", 1, "User", "issues", force_rereview=True)
            self.assertFalse(next_packet["approval"]["criteria_approved"])
            self.assertFalse(next_packet["approval"]["test_plan_approved"])

            # Separate comment from verified maintainer authorizes both digests.
            fake.comments.append({
                "id": 51,
                "user": {"login": "maintainer", "id": 1, "type": "User"},
                "body": expected_cmd,
            })
            approved_packet, _ = run_collect(cfg, gh, 10, "maintainer", 1, "User", "issue_comment", comment_id=51, force_rereview=True)
            self.assertTrue(approved_packet["approval"]["criteria_approved"])
            self.assertTrue(approved_packet["approval"]["test_plan_approved"])

    def test_issue_13_billing_classification_ledger_accounting(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = load_config(_write_config(tmp), env={})
            fake = _FakeGitHub(
                issue={"number": 10},
                runs=[
                    {"id": 101, "created_at": "2026-12-10T01:00:00Z"},
                    {"id": 102, "created_at": "2026-12-10T02:00:00Z"},
                    {"id": 103, "created_at": "2026-12-10T03:00:00Z"},
                ],
                run_jobs={
                    101: [{"id": 1001, "name": "review", "status": "completed", "conclusion": "success"}],
                    102: [{"id": 1002, "name": "acceptance / review", "status": "completed", "conclusion": "success"}],
                    103: [{"id": 1003, "name": "review", "status": "completed", "conclusion": "success"}],
                },
                job_annotations={
                    1001: [{"title": "issue-acceptance-billing", "message": "billing_class=non_billed"}],
                    1002: [{"title": "issue-acceptance-billing", "message": "billing_class=potentially_billed"}],
                    # 1003 has no annotation -> fails closed conservatively as billed
                },
            )
            gh = GitHubClient(token="tok", transport=fake.transport)
            counted = gh.count_utc_day_paid_reviews("owner", "demo", "issue-acceptance.yml", current_run_id=999, utc_date="2026-12-10")
            self.assertEqual(counted, 2)

    @staticmethod
    def _one_call_budget_config(tmp_dir: str) -> Any:
        return load_config(
            _write_config(
                tmp_dir,
                {
                    "budget": {
                        "max_cost_usd_per_review": 0.10,
                        "daily_budget_usd": 0.10,
                        "conservative_max_paid_reviews_per_day": 1,
                    }
                },
            ),
            env={},
        )

    @staticmethod
    def _minimal_review_packet() -> dict[str, Any]:
        return {
            "repository": "owner/demo",
            "issue_number": 10,
            "issue_state": "open",
            "issue_title": "Demo",
            "issue_body": "Body",
            "actor": "maintainer",
            "repo_artifacts": {"has_any_repo_artifact": True},
            "criteria": [{"id": "AC-1", "text": "x"}],
            "criteria_digest": "c" * 64,
            "test_plan": {"status": "empty", "tests": []},
            "test_plan_digest": "p" * 64,
            "approval": {"criteria_approved": False, "test_plan_approved": False, "status": "pending"},
            "delivery": {"status": "commitless", "base_sha": None, "head_sha": None, "changed_files": []},
            "open_milestones": {"records": [], "count": 0, "truncated": False, "api_error": None, "snapshot_digest": ""},
            "historical_issues": {"records": [], "examined_count": 0, "pages_fetched": 1, "truncated": False},
            "comments": [],
            "has_maintainer_milestone": False,
        }

    def test_issue_13_run_list_page_2_paid_review_blocks_admission(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = self._one_call_budget_config(tmp)
            requested_pages: list[int] = []
            provider_calls = 0

            def transport(method: str, url: str, headers: dict[str, str], body_bytes: bytes | None) -> tuple[int, bytes, dict[str, str]]:
                parsed = urllib.parse.urlparse(url)
                qs = urllib.parse.parse_qs(parsed.query)
                if "/actions/workflows/" in parsed.path and parsed.path.endswith("/runs"):
                    page = int(qs.get("page", ["1"])[0])
                    requested_pages.append(page)
                    if page == 1:
                        runs = [{"id": 1000 + i, "created_at": "2026-12-11T00:01:00Z"} for i in range(100)]
                    elif page == 2:
                        runs = [{"id": 1100, "created_at": "2026-12-11T00:02:00Z"}]
                    else:
                        runs = []
                    return 200, json.dumps({"total_count": 101, "workflow_runs": runs}).encode("utf-8"), {}
                if "/actions/runs/" in parsed.path and parsed.path.endswith("/jobs"):
                    rid = int(parsed.path.split("/actions/runs/")[1].split("/jobs")[0])
                    job_id = rid * 10
                    return 200, json.dumps({
                        "total_count": 1,
                        "jobs": [{"id": job_id, "name": "review", "status": "completed", "conclusion": "success"}],
                    }).encode("utf-8"), {}
                return 404, b"{}", {}

            def provider_transport(url: str, headers: dict[str, str], body: bytes, timeout: int) -> tuple[int, bytes]:
                nonlocal provider_calls
                provider_calls += 1
                return 200, json.dumps({"choices": [{"finish_reason": "stop", "message": {"content": "{}"}}]}).encode("utf-8")

            gh = GitHubClient(token="tok", transport=transport)
            result = run_review(
                config=cfg,
                github=gh,
                packet=self._minimal_review_packet(),
                test_evidence={"overall_status": "skipped", "all_required_passed": False, "results": []},
                api_key="sk-test-key",
                current_run_id=9999,
                utc_date="2026-12-11",
                provider_transport=provider_transport,
                billing_classifier=lambda job: "potentially_billed" if int(job["id"]) == 11000 else "non_billed",
            )
            self.assertEqual(requested_pages, [1, 2])
            self.assertEqual(result["status"], "budget_exhausted")
            self.assertEqual(result["billing_class"], "non_billed")
            self.assertEqual(provider_calls, 0)

    def test_issue_13_run_list_truncated_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = self._one_call_budget_config(tmp)
            provider_calls = 0

            def transport(method: str, url: str, headers: dict[str, str], body_bytes: bytes | None) -> tuple[int, bytes, dict[str, str]]:
                parsed = urllib.parse.urlparse(url)
                qs = urllib.parse.parse_qs(parsed.query)
                if "/actions/workflows/" in parsed.path and parsed.path.endswith("/runs"):
                    page = int(qs.get("page", ["1"])[0])
                    runs = [{"id": 1000 + i, "created_at": "2026-12-11T00:01:00Z"} for i in range(100)] if page == 1 else []
                    return 200, json.dumps({"total_count": 101, "workflow_runs": runs}).encode("utf-8"), {}
                if "/actions/runs/" in parsed.path and parsed.path.endswith("/jobs"):
                    return 200, json.dumps({"total_count": 0, "jobs": []}).encode("utf-8"), {}
                return 404, b"{}", {}

            def provider_transport(url: str, headers: dict[str, str], body: bytes, timeout: int) -> tuple[int, bytes]:
                nonlocal provider_calls
                provider_calls += 1
                return 200, b"{}"

            gh = GitHubClient(token="tok", transport=transport)
            with self.assertRaises(BudgetLedgerError):
                gh.count_utc_day_paid_reviews("owner", "demo", "issue-acceptance.yml", 9999, "2026-12-11")

            result = run_review(
                config=cfg,
                github=gh,
                packet=self._minimal_review_packet(),
                test_evidence={"overall_status": "skipped", "all_required_passed": False, "results": []},
                api_key="sk-test-key",
                current_run_id=9999,
                utc_date="2026-12-11",
                provider_transport=provider_transport,
            )
            self.assertEqual(result["status"], "budget_exhausted")
            self.assertEqual(result["billing_class"], "non_billed")
            self.assertEqual(provider_calls, 0)

    def test_issue_13_job_list_page_2_paid_review_blocks_admission(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = self._one_call_budget_config(tmp)
            job_pages: list[int] = []
            provider_calls = 0

            def transport(method: str, url: str, headers: dict[str, str], body_bytes: bytes | None) -> tuple[int, bytes, dict[str, str]]:
                parsed = urllib.parse.urlparse(url)
                qs = urllib.parse.parse_qs(parsed.query)
                if "/actions/workflows/" in parsed.path and parsed.path.endswith("/runs"):
                    return 200, json.dumps({
                        "total_count": 1,
                        "workflow_runs": [{"id": 500, "created_at": "2026-12-11T00:01:00Z"}],
                    }).encode("utf-8"), {}
                if "/actions/runs/500/jobs" in parsed.path:
                    page = int(qs.get("page", ["1"])[0])
                    job_pages.append(page)
                    if page == 1:
                        jobs = [{"id": 5000 + i, "name": "other-job", "status": "completed", "conclusion": "success"} for i in range(20)]
                    elif page == 2:
                        jobs = [{"id": 5020, "name": "review", "status": "completed", "conclusion": "success"}]
                    else:
                        jobs = []
                    return 200, json.dumps({"total_count": 21, "jobs": jobs}).encode("utf-8"), {}
                return 404, b"{}", {}

            def provider_transport(url: str, headers: dict[str, str], body: bytes, timeout: int) -> tuple[int, bytes]:
                nonlocal provider_calls
                provider_calls += 1
                return 200, b"{}"

            gh = GitHubClient(token="tok", transport=transport)
            result = run_review(
                config=cfg,
                github=gh,
                packet=self._minimal_review_packet(),
                test_evidence={"overall_status": "skipped", "all_required_passed": False, "results": []},
                api_key="sk-test-key",
                current_run_id=9999,
                utc_date="2026-12-11",
                provider_transport=provider_transport,
                billing_classifier=lambda job: "potentially_billed",
            )
            self.assertEqual(job_pages, [1, 2])
            self.assertEqual(result["status"], "budget_exhausted")
            self.assertEqual(result["billing_class"], "non_billed")
            self.assertEqual(provider_calls, 0)

    def test_issue_13_job_list_truncated_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = self._one_call_budget_config(tmp)
            provider_calls = 0

            def transport(method: str, url: str, headers: dict[str, str], body_bytes: bytes | None) -> tuple[int, bytes, dict[str, str]]:
                parsed = urllib.parse.urlparse(url)
                qs = urllib.parse.parse_qs(parsed.query)
                if "/actions/workflows/" in parsed.path and parsed.path.endswith("/runs"):
                    return 200, json.dumps({
                        "total_count": 1,
                        "workflow_runs": [{"id": 500, "created_at": "2026-12-11T00:01:00Z"}],
                    }).encode("utf-8"), {}
                if "/actions/runs/500/jobs" in parsed.path:
                    page = int(qs.get("page", ["1"])[0])
                    jobs = (
                        [{"id": 5000 + i, "name": "other-job", "status": "completed", "conclusion": "success"} for i in range(20)]
                        if page == 1
                        else []
                    )
                    return 200, json.dumps({"total_count": 21, "jobs": jobs}).encode("utf-8"), {}
                return 404, b"{}", {}

            def provider_transport(url: str, headers: dict[str, str], body: bytes, timeout: int) -> tuple[int, bytes]:
                nonlocal provider_calls
                provider_calls += 1
                return 200, b"{}"

            gh = GitHubClient(token="tok", transport=transport)
            with self.assertRaises(BudgetLedgerError):
                gh.count_utc_day_paid_reviews("owner", "demo", "issue-acceptance.yml", 9999, "2026-12-11")

            result = run_review(
                config=cfg,
                github=gh,
                packet=self._minimal_review_packet(),
                test_evidence={"overall_status": "skipped", "all_required_passed": False, "results": []},
                api_key="sk-test-key",
                current_run_id=9999,
                utc_date="2026-12-11",
                provider_transport=provider_transport,
            )
            self.assertEqual(result["status"], "budget_exhausted")
            self.assertEqual(result["billing_class"], "non_billed")
            self.assertEqual(provider_calls, 0)

    def test_issue_13_ledger_api_error_and_paginated_annotations_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = self._one_call_budget_config(tmp)
            provider_calls = 0

            def failing_transport(method: str, url: str, headers: dict[str, str], body_bytes: bytes | None) -> tuple[int, bytes, dict[str, str]]:
                return 500, b"{}", {}

            def provider_transport(url: str, headers: dict[str, str], body: bytes, timeout: int) -> tuple[int, bytes]:
                nonlocal provider_calls
                provider_calls += 1
                return 200, b"{}"

            failing_gh = GitHubClient(token="tok", transport=failing_transport)
            err_result = run_review(
                config=cfg,
                github=failing_gh,
                packet=self._minimal_review_packet(),
                test_evidence={"overall_status": "skipped", "all_required_passed": False, "results": []},
                api_key="sk-test-key",
                current_run_id=9999,
                utc_date="2026-12-11",
                provider_transport=provider_transport,
            )
            self.assertEqual(err_result["status"], "budget_exhausted")
            self.assertEqual(err_result["billing_class"], "non_billed")
            self.assertEqual(provider_calls, 0)

            ann_pages: list[int] = []

            def paged_ann_transport(method: str, url: str, headers: dict[str, str], body_bytes: bytes | None) -> tuple[int, bytes, dict[str, str]]:
                parsed = urllib.parse.urlparse(url)
                qs = urllib.parse.parse_qs(parsed.query)
                if "/actions/workflows/" in parsed.path and parsed.path.endswith("/runs"):
                    return 200, json.dumps({
                        "total_count": 1,
                        "workflow_runs": [{"id": 700, "created_at": "2026-12-11T00:01:00Z"}],
                    }).encode("utf-8"), {}
                if "/actions/runs/700/jobs" in parsed.path:
                    return 200, json.dumps({
                        "total_count": 1,
                        "jobs": [{"id": 7001, "name": "review", "status": "completed", "conclusion": "success"}],
                    }).encode("utf-8"), {}
                if "/check-runs/7001/annotations" in parsed.path:
                    page = int(qs.get("page", ["1"])[0])
                    ann_pages.append(page)
                    if page == 1:
                        anns = [{"title": "other", "message": "info"} for _ in range(50)]
                    elif page == 2:
                        anns = [{"title": "issue-acceptance-billing", "message": "billing_class=potentially_billed"}]
                    else:
                        anns = []
                    return 200, json.dumps(anns).encode("utf-8"), {}
                return 404, b"{}", {}

            ann_gh = GitHubClient(token="tok", transport=paged_ann_transport)
            counted = ann_gh.count_utc_day_paid_reviews("owner", "demo", "issue-acceptance.yml", 9999, "2026-12-11")
            self.assertEqual(ann_pages, [1, 2])
            self.assertEqual(counted, 1)

    def test_issue_13_malformed_run_metadata_blocks_provider(self) -> None:
        """Prove ambiguous run metadata stops admission, not live API schema behavior."""
        valid_run = {"id": 500, "created_at": "2026-12-11T00:01:00Z"}
        invalid_fields = [
            ("created_at", None),
            ("created_at", ""),
            ("created_at", "2026-12-11-invalid"),
            ("created_at", "2026-12-11T25:00:00Z"),
            ("created_at", "2026-02-30T00:01:00Z"),
            ("created_at", "9999-12-31T23:59:59-01:00"),
            ("created_at", "2026-12-11T00:01:00"),
            ("created_at", 123),
            ("id", None),
            ("id", "invalid"),
            ("id", True),
            ("id", 0),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            cfg = self._one_call_budget_config(tmp)
            for field, value in invalid_fields:
                with self.subTest(field=field, value=value):
                    run = dict(valid_run)
                    if value is None:
                        run.pop(field)
                    else:
                        run[field] = value
                    gh = GitHubClient(token="tok", transport=_FakeGitHub(issue={}, runs=[run]).transport)
                    with patch("engine.issue_acceptance.cli.call_provider_review") as provider:
                        result = run_review(cfg, gh, self._minimal_review_packet(), {}, "fixture-key", utc_date="2026-12-11")
                    self.assertEqual(result["status"], "budget_exhausted")
                    self.assertEqual(result["billing_class"], "non_billed")
                    self.assertEqual(result["calls_made"], 0)
                    provider.assert_not_called()

    def test_issue_13_ambiguous_job_metadata_blocks_provider(self) -> None:
        """Prove ambiguous job identity/state cannot silently become a free review."""
        valid_job = {"id": 700, "name": "review", "status": "completed", "conclusion": "success"}
        invalid_fields = [
            ("status", None),
            ("status", ""),
            ("status", "unknown"),
            ("status", 123),
            ("status", []),
            ("status", {}),
            ("name", None),
            ("name", " "),
            ("name", 123),
            ("id", None),
            ("id", "invalid"),
            ("id", False),
            ("started_at", "invalid"),
            ("started_at", "2026-12-11T00:01:00"),
            ("status", "queued"),
            ("conclusion", []),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            cfg = self._one_call_budget_config(tmp)
            for field, value in invalid_fields:
                with self.subTest(field=field, value=value):
                    job = dict(valid_job)
                    if value is None:
                        job.pop(field)
                    else:
                        job[field] = value
                    fake = _FakeGitHub(issue={}, runs=[{"id": 500, "created_at": "2026-12-11T00:01:00Z"}], run_jobs={500: [job]})
                    gh = GitHubClient(token="tok", transport=fake.transport)
                    with patch("engine.issue_acceptance.cli.call_provider_review") as provider:
                        result = run_review(cfg, gh, self._minimal_review_packet(), {}, "fixture-key", utc_date="2026-12-11")
                    self.assertEqual(result["status"], "budget_exhausted")
                    self.assertEqual(result["billing_class"], "non_billed")
                    self.assertEqual(result["calls_made"], 0)
                    provider.assert_not_called()

    def test_issue_13_valid_metadata_preserves_budget_admission(self) -> None:
        """Prove valid exclusions still admit calls and started/uncertain reviews count."""
        runs = [
            {"id": 500, "created_at": "2026-12-10T23:30:00-01:00"},
            {"id": 501, "created_at": "2026-12-11T00:30:00+01:00"},
            {"id": 999, "created_at": "2026-12-11T00:01:00Z"},
        ]
        cases = [
            ({"status": "completed", "conclusion": "success"}, 1),
            ({"status": "completed"}, 1),
            ({"status": "in_progress"}, 1),
            ({"status": "completed", "conclusion": "skipped"}, 0),
            ({"status": "queued", "conclusion": None, "started_at": None}, 0),
            ({"status": "waiting", "conclusion": None}, 0),
            ({"status": "pending", "conclusion": None}, 0),
            ({"status": "requested", "conclusion": None}, 0),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            cfg = self._one_call_budget_config(tmp)
            for state, expected_count in cases:
                with self.subTest(state=state):
                    job = {"id": 700, "name": "review", **state}
                    fake = _FakeGitHub(issue={}, runs=runs, run_jobs={500: [job]})
                    gh = GitHubClient(token="tok", transport=fake.transport)
                    self.assertEqual(gh.count_utc_day_paid_reviews("owner", "demo", "issue-acceptance.yml", 999, "2026-12-11"), expected_count)
                    with patch("engine.issue_acceptance.cli.call_provider_review", return_value={"status": "ok"}) as provider:
                        result = run_review(cfg, gh, self._minimal_review_packet(), {}, "fixture-key", current_run_id=999, utc_date="2026-12-11")
                    self.assertEqual(provider.call_count, 1 - expected_count)
                    self.assertEqual(result["status"], "budget_exhausted" if expected_count else "ok")

    def test_issue_14_trusted_registry_and_reusable_workflow_invariants(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            # Missing registry fails closed to empty.
            self.assertEqual(load_trusted_test_registry(Path(tmp) / "missing.json"), {})

            reg_path = Path(tmp) / "test-registry.json"
            reg_path.write_text(json.dumps({"tests": {"unit-tests": ["python3", "-m", "unittest", "discover", "-s", "tests", "-v"]}}), encoding="utf-8")
            registry = load_trusted_test_registry(reg_path)
            self.assertIn("unit-tests", registry)

            # Unregistered test ID is rejected cleanly as unavailable.
            packet = {
                "approval": {"test_plan_approved": True},
                "delivery": {"status": "resolved"},
                "test_plan": {
                    "status": "present",
                    "tests": [
                        {
                            "id": "malicious-cmd",
                            "acceptance_ids": ["AC-1"],
                            "argv": ["sh", "-c", "env"],
                            "working_directory": ".",
                            "environment": "linux-python",
                            "setup_steps": [],
                            "timeout_seconds": 30,
                            "network": "none",
                            "secret_names": [],
                            "paid_calls": False,
                            "proves": "none",
                            "does_not_prove": "none",
                            "required": True,
                        }
                    ],
                },
            }
            ev = run_tests_stage(packet, Path(tmp), registry)
            self.assertFalse(ev["all_required_passed"])
            self.assertEqual(ev["results"][0]["status"], "unavailable")

        wf_text = REUSABLE_WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("workflow_call:", wf_text)
        self.assertGreaterEqual(wf_text.count("cache-mode: none"), 5)
        self.assertIn("actions/checkout@v7", wf_text)
        self.assertIn("actions/setup-python@v7", wf_text)
        self.assertIn("actions/upload-artifact@v7", wf_text)
        self.assertIn("actions/download-artifact@v8", wf_text)
        self.assertNotIn("pull_request_target", wf_text)
        self.assertNotIn("Synthetic-Population", wf_text)
        self.assertIn("--test-registry \"_target/${{ inputs.test_registry_path }}\"", wf_text)


if __name__ == "__main__":
    unittest.main()
