"""CLI and stage orchestrators for collect, run-tests, review, and publish."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path
from typing import Any, Callable

from .config import ConfigError, PipelineConfig, load_config
from .github_api import (
    BudgetLedgerError,
    GitHubAPIError,
    GitHubClient,
    extract_review_key_from_comment,
    is_halted_placeholder_comment,
    is_verified_publisher_comment,
)
from .guardrails import (
    PublishDecision,
    render_deterministic_status,
    render_static_external_notice,
    validate_and_render,
)
from .parser import (
    compute_review_key,
    detect_repo_artifacts,
    extract_acceptance_criteria,
    extract_delivery_refs,
    extract_maintainer_approvals,
    extract_test_plan,
    sha256_canonical,
)
from .provider import build_review_prompts, call_provider_review
from .sanitizer import generate_nonce
from .test_runner import load_trusted_test_registry, run_authorized_tests

_DEFAULT_WORKFLOW_FILE = "issue-acceptance.yml"


def _list_repo_files(repo_root: Path) -> list[str]:
    if not repo_root.is_dir():
        return []
    files: list[str] = []
    for path in sorted(repo_root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(repo_root).as_posix()
        if rel.startswith(".git/") or "/__pycache__/" in f"/{rel}":
            continue
        files.append(rel)
        if len(files) >= 500:
            break
    return files


def _write_github_outputs(outputs: dict[str, str], output_path: str | None) -> None:
    if not output_path:
        return
    with Path(output_path).open("a", encoding="utf-8") as fh:
        for key, value in outputs.items():
            clean_val = str(value).replace("\r", " ").replace("\n", " ")
            fh.write(f"{key}={clean_val}\n")


def _serialize_comments(comments: list[dict[str, Any]], config: PipelineConfig) -> list[dict[str, Any]]:
    serialized: list[dict[str, Any]] = []
    for c in comments:
        user = c.get("user") or {}
        serialized.append(
            {
                "id": int(c.get("id") or 0),
                "author": str(user.get("login") or ""),
                "author_id": user.get("id"),
                "author_type": str(user.get("type") or "User"),
                "body": str(c.get("body") or ""),
                "updated_at": str(c.get("updated_at") or ""),
                "is_verified_publisher": is_verified_publisher_comment(c, config),
                "is_halted_placeholder": is_halted_placeholder_comment(c, config),
            }
        )
    return serialized


def run_collect(
    config: PipelineConfig,
    github: GitHubClient,
    issue_number: int,
    actor: str,
    actor_id: int | None,
    actor_type: str | None,
    event_name: str,
    comment_id: int | None = None,
    force_rereview: bool = False,
    repo_root: Path | None = None,
) -> tuple[dict[str, Any], dict[str, str]]:
    """Execute Stage 1 (Collect): gate actor, load Issue + Open Milestones + history, resolve commits."""
    owner, repo = config.owner_repo
    if config.disabled:
        packet = {"status": "disabled", "issue_number": issue_number, "repository": config.repository}
        return packet, {
            "should_run_tests": "false",
            "should_review": "false",
            "should_publish": "false",
            "head_sha": "",
            "skip_reason": "pipeline_disabled",
        }

    issue = github.get_issue(owner, repo, issue_number)
    if "pull_request" in issue:
        packet = {"status": "ignored_pr", "issue_number": issue_number, "repository": config.repository}
        return packet, {
            "should_run_tests": "false",
            "should_review": "false",
            "should_publish": "false",
            "head_sha": "",
            "skip_reason": "pull_request_payload",
        }

    all_comments = github.fetch_all_comments(owner, repo, issue_number)

    trigger_comment = None
    if event_name == "issue_comment" and comment_id is not None:
        trigger_comment = next((c for c in all_comments if int(c.get("id") or 0) == int(comment_id)), None)
        if trigger_comment is not None and is_verified_publisher_comment(trigger_comment, config):
            packet = {"status": "ignored_publisher_self_event", "issue_number": issue_number}
            return packet, {
                "should_run_tests": "false",
                "should_review": "false",
                "should_publish": "false",
                "head_sha": "",
                "skip_reason": "verified_publisher_self_comment",
            }

    trigger_association: str | None = None
    if trigger_comment is not None:
        trigger_association = str(trigger_comment.get("author_association") or "")
    elif event_name == "issues":
        issue_author = str((issue.get("user") or {}).get("login") or "")
        if issue_author and actor == issue_author:
            trigger_association = str(issue.get("author_association") or "")
        else:
            for c in all_comments:
                if str((c.get("user") or {}).get("login") or "") == actor:
                    assoc = str(c.get("author_association") or "").upper()
                    if assoc in {"OWNER", "MEMBER", "COLLABORATOR"}:
                        trigger_association = assoc
                        break

    auth = github.check_actor_authorized(
        owner,
        repo,
        actor,
        actor_id,
        actor_type,
        config,
        author_association=trigger_association,
        event_name=event_name,
    )
    if not auth.authorized:
        if config.external_contributor_policy == "static_notice":
            review_key = compute_review_key(
                {
                    "repository": config.repository,
                    "issue_number": issue_number,
                    "external_static_notice": True,
                    "actor": auth.actor,
                }
            )
            packet = {
                "status": "unauthorized_static_notice",
                "issue_number": issue_number,
                "repository": config.repository,
                "actor": auth.actor,
                "actor_reason": auth.reason,
                "review_key": review_key,
            }
            return packet, {
                "should_run_tests": "false",
                "should_review": "false",
                "should_publish": "true",
                "head_sha": "",
                "skip_reason": f"static_notice:{auth.reason}",
            }

        packet = {
            "status": "unauthorized_silent_wait",
            "issue_number": issue_number,
            "repository": config.repository,
            "actor": auth.actor,
            "actor_reason": auth.reason,
        }
        return packet, {
            "should_run_tests": "false",
            "should_review": "false",
            "should_publish": "false",
            "head_sha": "",
            "skip_reason": f"silent_wait:{auth.reason}",
        }

    non_publisher_raw = [c for c in all_comments if not is_verified_publisher_comment(c, config)]

    authorized_commenters: dict[str, bool] = {}
    for c in non_publisher_raw:
        u = c.get("user") or {}
        login = str(u.get("login") or "")
        if not login or login in authorized_commenters:
            continue
        c_auth = github.check_actor_authorized(
            owner,
            repo,
            login,
            u.get("id"),
            str(u.get("type") or "User"),
            config,
            author_association=str(c.get("author_association") or ""),
        )
        authorized_commenters[login] = c_auth.authorized

    issue_title = str(issue.get("title") or "")
    issue_body = str(issue.get("body") or "")
    has_maintainer_milestone = bool(issue.get("milestone"))
    criteria, criteria_digest = extract_acceptance_criteria(issue_body)
    test_plan = extract_test_plan(issue_body)
    approval = extract_maintainer_approvals(
        non_publisher_raw,
        authorized_commenters,
        criteria_digest,
        test_plan.test_plan_digest,
    )
    delivery_refs = extract_delivery_refs(issue_body, non_publisher_raw)
    repo_artifacts = detect_repo_artifacts(issue_body, non_publisher_raw, delivery_refs, criteria, test_plan)
    delivery = github.resolve_candidate_revisions(
        owner,
        repo,
        delivery_refs,
        default_branch=config.default_branch,
    )
    open_milestones = github.fetch_open_milestones(
        owner,
        repo,
        max_milestones=config.corpus.max_open_milestones,
        max_pages=config.corpus.milestone_max_pages,
        per_page=config.corpus.milestone_per_page,
    )
    historical = github.fetch_historical_issues(
        owner,
        repo,
        exclude_issue_number=issue_number,
        max_issues=config.corpus.max_historical_issues,
        max_pages=config.corpus.max_pages,
        per_page=config.corpus.per_page,
    )

    non_pub_fingerprint_items = [
        {
            "id": int(c.get("id") or 0),
            "author": str((c.get("user") or {}).get("login") or ""),
            "body_sha256": sha256_canonical(str(c.get("body") or "")),
        }
        for c in non_publisher_raw
    ]
    snapshot_digest = sha256_canonical(
        {
            "title": issue_title,
            "body": issue_body,
            "non_publisher_comments": non_pub_fingerprint_items,
            "has_maintainer_milestone": has_maintainer_milestone,
        }
    )

    review_key = compute_review_key(
        {
            "repository": config.repository,
            "issue_number": issue_number,
            "snapshot_digest": snapshot_digest,
            "criteria_digest": criteria_digest,
            "test_plan_digest": test_plan.test_plan_digest,
            "approval_status": approval.status,
            "open_milestones_digest": open_milestones.get("snapshot_digest", ""),
            "base_sha": delivery.get("base_sha"),
            "head_sha": delivery.get("head_sha"),
            "reviewer_version": config.reviewer_version,
            "force_rereview": bool(force_rereview),
        }
    )

    if not force_rereview:
        for c in reversed(all_comments):
            existing_key = extract_review_key_from_comment(c, config)
            if existing_key is not None:
                if existing_key == review_key:
                    packet = {
                        "status": "duplicate_review_key",
                        "issue_number": issue_number,
                        "review_key": review_key,
                    }
                    return packet, {
                        "should_run_tests": "false",
                        "should_review": "false",
                        "should_publish": "false",
                        "head_sha": "",
                        "skip_reason": "duplicate_review_key",
                    }
                break

    packet = {
        "status": "ready",
        "repository": config.repository,
        "issue_number": issue_number,
        "issue_state": str(issue.get("state") or "open"),
        "issue_title": issue_title,
        "issue_body": issue_body,
        "has_maintainer_milestone": has_maintainer_milestone,
        "actor": auth.actor,
        "actor_permission": auth.permission,
        "comments": _serialize_comments(all_comments, config),
        "criteria": criteria,
        "criteria_digest": criteria_digest,
        "test_plan": {
            "status": test_plan.status,
            "tests": list(test_plan.tests),
            "error": test_plan.error,
        },
        "test_plan_digest": test_plan.test_plan_digest,
        "approval": {
            "criteria_approved": approval.criteria_approved,
            "test_plan_approved": approval.test_plan_approved,
            "approving_actor": approval.approving_actor,
            "approval_comment_id": approval.approval_comment_id,
            "approved_criteria_digest": approval.approved_criteria_digest,
            "approved_test_plan_digest": approval.approved_test_plan_digest,
            "status": approval.status,
        },
        "repo_artifacts": repo_artifacts,
        "delivery": delivery,
        "open_milestones": open_milestones,
        "historical_issues": historical,
        "repo_files": _list_repo_files(repo_root or Path.cwd()),
        "snapshot_digest": snapshot_digest,
        "review_key": review_key,
    }

    should_run_tests = (
        delivery["status"] == "resolved"
        and approval.test_plan_approved
        and test_plan.status == "present"
        and len(test_plan.tests) > 0
    )
    should_review = delivery["status"] != "needs_clarification"
    outputs = {
        "should_run_tests": "true" if should_run_tests else "false",
        "should_review": "true" if should_review else "false",
        "should_publish": "true",
        "head_sha": str(delivery.get("head_sha") or ""),
        "skip_reason": "",
    }
    return packet, outputs


def run_tests_stage(
    packet: dict[str, Any],
    candidate_dir: Path,
    trusted_registry: dict[str, tuple[str, ...]],
) -> dict[str, Any]:
    """Execute Stage 2 (Run Authorized Tests) in isolation."""
    from .parser import TestPlanParseResult

    tp_raw = packet.get("test_plan") or {}
    test_plan = TestPlanParseResult(
        status=str(tp_raw.get("status") or "missing"),
        tests=tuple(tp_raw.get("tests") or []),
        test_plan_digest=str(packet.get("test_plan_digest") or ""),
        error=tp_raw.get("error"),
    )
    return run_authorized_tests(
        test_plan=test_plan,
        test_plan_approved=bool((packet.get("approval") or {}).get("test_plan_approved", False)),
        delivery_status=str((packet.get("delivery") or {}).get("status") or "commitless"),
        candidate_dir=candidate_dir,
        trusted_registry=trusted_registry,
    )


def run_review(
    config: PipelineConfig,
    github: GitHubClient | None,
    packet: dict[str, Any],
    test_evidence: dict[str, Any],
    api_key: str,
    current_run_id: int | None = None,
    utc_date: str | None = None,
    provider_transport: Any = None,
    prior_paid_reviews_today: int | None = None,
    workflow_file: str = _DEFAULT_WORKFLOW_FILE,
    billing_classifier: Callable[[dict[str, Any]], str | None] | None = None,
) -> dict[str, Any]:
    """Execute Stage 3 (Review): enforce daily UTC budget and invoke provider with randomized nonces."""
    if packet.get("delivery", {}).get("status") == "needs_clarification":
        return {
            "status": "deterministic_status",
            "verdict": "needs_clarification",
            "reason": str(packet["delivery"].get("reason") or "Candidate revision needs clarification"),
            "billing_class": "non_billed",
            "calls_made": 0,
            "usage": {},
            "payload": None,
        }

    today = utc_date or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    if prior_paid_reviews_today is not None:
        started_today = prior_paid_reviews_today
    elif github is not None:
        owner, repo = config.owner_repo
        try:
            started_today = github.count_utc_day_paid_reviews(
                owner,
                repo,
                workflow_file,
                current_run_id=current_run_id,
                utc_date=today,
                billing_classifier=billing_classifier,
            )
        except (BudgetLedgerError, GitHubAPIError) as exc:
            return {
                "status": "budget_exhausted",
                "verdict": "budget_exhausted",
                "reason": f"Daily UTC budget ledger incomplete or unavailable ({exc}); failing closed to prevent overspend",
                "billing_class": "non_billed",
                "calls_made": 0,
                "usage": {"utc_date": today, "ledger_error": str(exc)},
                "payload": None,
            }
    else:
        started_today = 0

    projected_spend = (started_today + 1) * config.budget.max_cost_usd_per_review
    if (
        started_today >= config.budget.conservative_max_paid_reviews_per_day
        or projected_spend > config.budget.daily_budget_usd + 1e-9
    ):
        return {
            "status": "budget_exhausted",
            "verdict": "budget_exhausted",
            "reason": (
                f"Daily UTC budget exhausted ({started_today} review(s) started on {today}; "
                f"limit {config.budget.conservative_max_paid_reviews_per_day} / ${config.budget.daily_budget_usd:.2f})"
            ),
            "billing_class": "non_billed",
            "calls_made": 0,
            "usage": {"started_today": started_today, "utc_date": today},
            "payload": None,
        }

    nonce = generate_nonce()
    sys_prompt, user_prompt, prompt_truncated = build_review_prompts(
        packet=packet,
        test_evidence=test_evidence,
        nonce=nonce,
        max_input_tokens=config.budget.max_input_tokens,
    )
    result = call_provider_review(
        config=config,
        api_key=api_key,
        system_prompt=sys_prompt,
        user_prompt=user_prompt,
        transport=provider_transport,
    )
    result["prompt_truncated"] = prompt_truncated
    result["utc_date"] = today
    result["prior_started_today"] = started_today
    return result


def _recheck_freshness(
    config: PipelineConfig,
    github: GitHubClient,
    packet: dict[str, Any],
) -> tuple[bool, str]:
    owner, repo = config.owner_repo
    issue_number = int(packet["issue_number"])
    live_issue = github.get_issue(owner, repo, issue_number)
    live_comments = github.fetch_all_comments(owner, repo, issue_number)
    live_non_pub = [c for c in live_comments if not is_verified_publisher_comment(c, config)]

    live_title = str(live_issue.get("title") or "")
    live_body = str(live_issue.get("body") or "")
    live_has_milestone = bool(live_issue.get("milestone"))
    live_non_pub_fp = [
        {
            "id": int(c.get("id") or 0),
            "author": str((c.get("user") or {}).get("login") or ""),
            "body_sha256": sha256_canonical(str(c.get("body") or "")),
        }
        for c in live_non_pub
    ]
    live_snapshot = sha256_canonical(
        {
            "title": live_title,
            "body": live_body,
            "non_publisher_comments": live_non_pub_fp,
            "has_maintainer_milestone": live_has_milestone,
        }
    )
    if live_snapshot != packet.get("snapshot_digest"):
        return False, "Input snapshot (Issue title/body/comments/milestone) changed during review execution"

    _, live_criteria_digest = extract_acceptance_criteria(live_body)
    if live_criteria_digest != packet.get("criteria_digest"):
        return False, "Acceptance criteria changed during review execution"

    live_plan = extract_test_plan(live_body)
    if live_plan.test_plan_digest != packet.get("test_plan_digest"):
        return False, "Authorized test plan changed during review execution"

    live_milestones = github.fetch_open_milestones(
        owner,
        repo,
        max_milestones=config.corpus.max_open_milestones,
        max_pages=config.corpus.milestone_max_pages,
        per_page=config.corpus.milestone_per_page,
    )
    packet_ms = packet.get("open_milestones") or {}
    if live_milestones.get("api_error"):
        return False, f"Open Milestones recheck failed ({live_milestones['api_error']})"
    if live_milestones.get("snapshot_digest") != packet_ms.get("snapshot_digest"):
        return False, "Open Milestones snapshot changed during review execution"

    delivery = packet.get("delivery") or {}
    if delivery.get("status") == "resolved" and isinstance(delivery.get("pull_request"), int):
        pr_data = github.request_json("GET", f"/repos/{owner}/{repo}/pulls/{delivery['pull_request']}")
        live_pr_head = str(((pr_data.get("head") or {}).get("sha")) or "").lower()
        live_pr_merged = bool(pr_data.get("merged"))
        live_merge_sha = str(pr_data.get("merge_commit_sha") or "").lower() if live_pr_merged else ""
        allowed_live_heads = {s for s in (live_pr_head, live_merge_sha) if s}
        expected_head = str(delivery.get("head_sha") or "").lower()
        if allowed_live_heads and expected_head not in allowed_live_heads:
            return False, f"PR head moved from {delivery.get('head_sha')} to {live_pr_head or live_merge_sha}"

    return True, "fresh"


def _publish_comment(
    github: GitHubClient,
    owner: str,
    repo: str,
    issue_number: int,
    body: str,
    config: PipelineConfig,
) -> None:
    if config.comment_mode == "append":
        github.post_comment(owner, repo, issue_number, body)
    else:
        github.upsert_summary_comment(owner, repo, issue_number, body, config)


def run_publish(
    config: PipelineConfig,
    github: GitHubClient,
    packet: dict[str, Any],
    test_evidence: dict[str, Any],
    review_result: dict[str, Any],
    actions_run_url: str,
) -> PublishDecision:
    """Execute Stage 4 (Publish): verify freshness, apply guardrails, comment, and optionally close."""
    owner, repo = config.owner_repo
    issue_number = int(packet["issue_number"])

    if packet.get("status") == "unauthorized_static_notice":
        decision = render_static_external_notice(packet["review_key"], actions_run_url)
        _publish_comment(github, owner, repo, issue_number, decision.comment_body, config)
        return decision

    fresh, drift_reason = _recheck_freshness(config, github, packet)
    if not fresh:
        decision = render_deterministic_status(
            verdict="stale",
            reason=drift_reason,
            packet=packet,
            test_evidence=test_evidence,
            config=config,
            actions_run_url=actions_run_url,
        )
        _publish_comment(github, owner, repo, issue_number, decision.comment_body, config)
        return decision

    status = review_result.get("status")
    if status == "deterministic_status":
        decision = render_deterministic_status(
            verdict=str(review_result.get("verdict") or "needs_clarification"),
            reason=str(review_result.get("reason") or "needs_clarification"),
            packet=packet,
            test_evidence=test_evidence,
            config=config,
            actions_run_url=actions_run_url,
        )
    elif status in {"budget_exhausted", "unavailable"}:
        decision = render_deterministic_status(
            verdict=status,
            reason=str(review_result.get("reason") or status),
            packet=packet,
            test_evidence=test_evidence,
            config=config,
            actions_run_url=actions_run_url,
        )
    elif status == "ok":
        decision = validate_and_render(
            model_payload=review_result.get("payload"),
            packet=packet,
            test_evidence=test_evidence,
            config=config,
            actions_run_url=actions_run_url,
        )
    else:
        decision = render_deterministic_status(
            verdict="unavailable",
            reason=f"Unexpected review status: {status}",
            packet=packet,
            test_evidence=test_evidence,
            config=config,
            actions_run_url=actions_run_url,
        )

    if decision.action == "silent_skip_out_of_scope":
        print(
            json.dumps(
                {
                    "audit": "silent_skip_out_of_scope",
                    "repository": config.repository,
                    "issue_number": issue_number,
                    "review_key": packet["review_key"],
                    "reason": decision.reason,
                },
                ensure_ascii=True,
            )
        )
        return decision

    _publish_comment(github, owner, repo, issue_number, decision.comment_body, config)
    if decision.close_completed:
        github.close_issue_as_completed(owner, repo, issue_number)
    elif decision.close_not_planned:
        github.close_issue_as_not_planned(owner, repo, issue_number)
    return decision


def _build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Reusable Issue acceptance review pipeline CLI")
    sub = p.add_subparsers(dest="command", required=True)

    for name in ("collect", "run-tests", "review", "publish"):
        sp = sub.add_parser(name)
        sp.add_argument("--config", default=".github/issue-acceptance/config.json")
        sp.add_argument("--work-dir", required=True)
        if name == "run-tests":
            sp.add_argument("--candidate-dir", required=True)
            sp.add_argument("--test-registry", default=".github/issue-acceptance/test-registry.json")
        if name == "collect":
            sp.add_argument("--repo-root", default=".")
        if name == "review":
            sp.add_argument("--workflow-file", default=_DEFAULT_WORKFLOW_FILE)
    return p


def main(argv: list[str] | None = None) -> int:
    args = _build_arg_parser().parse_args(argv)
    work_dir = Path(args.work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    try:
        config = load_config(args.config)
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2

    gh_token = os.environ.get("GITHUB_TOKEN", "")
    run_id_raw = os.environ.get("GITHUB_RUN_ID", "")
    run_id = int(run_id_raw) if run_id_raw.isdigit() else None
    server_url = os.environ.get("GITHUB_SERVER_URL", "https://github.com").rstrip("/")
    actions_run_url = (
        f"{server_url}/{config.repository}/actions/runs/{run_id}"
        if run_id is not None
        else f"{server_url}/{config.repository}/actions"
    )

    if args.command == "collect":
        issue_number = int(os.environ.get("ISSUE_NUMBER") or os.environ.get("INPUT_ISSUE_NUMBER") or "0")
        actor = os.environ.get("EVENT_ACTOR", "").strip()
        actor_id_raw = os.environ.get("EVENT_ACTOR_ID", "").strip()
        actor_id = int(actor_id_raw) if actor_id_raw.isdigit() else None
        actor_type = os.environ.get("EVENT_ACTOR_TYPE", "").strip() or "User"
        event_name = os.environ.get("GITHUB_EVENT_NAME", "").strip()
        comment_id_raw = os.environ.get("EVENT_COMMENT_ID", "").strip()
        comment_id = int(comment_id_raw) if comment_id_raw.isdigit() else None
        force_rereview = os.environ.get("INPUT_FORCE_REREVIEW", "").strip().lower() == "true"

        github = GitHubClient(token=gh_token)
        packet, outputs = run_collect(
            config=config,
            github=github,
            issue_number=issue_number,
            actor=actor,
            actor_id=actor_id,
            actor_type=actor_type,
            event_name=event_name,
            comment_id=comment_id,
            force_rereview=force_rereview,
            repo_root=Path(args.repo_root),
        )
        (work_dir / "collect-packet.json").write_text(json.dumps(packet, indent=2), encoding="utf-8")
        _write_github_outputs(outputs, os.environ.get("GITHUB_OUTPUT"))
        return 0

    packet = json.loads((work_dir / "collect-packet.json").read_text(encoding="utf-8"))

    if args.command == "run-tests":
        registry = load_trusted_test_registry(args.test_registry)
        evidence = run_tests_stage(packet, candidate_dir=Path(args.candidate_dir), trusted_registry=registry)
        (work_dir / "test-evidence.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
        return 0

    evidence_path = work_dir / "test-evidence.json"
    if evidence_path.is_file():
        test_evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    else:
        test_evidence = {
            "overall_status": "skipped",
            "all_required_passed": False,
            "results": [],
            "reason": "run_authorized_tests_not_executed",
        }

    if args.command == "review":
        github = GitHubClient(token=gh_token) if gh_token else None
        api_key = (
            os.environ.get(config.provider.api_key_secret_name, "")
            or os.environ.get("REVIEW_API_KEY", "")
        )
        result = run_review(
            config=config,
            github=github,
            packet=packet,
            test_evidence=test_evidence,
            api_key=api_key,
            current_run_id=run_id,
            workflow_file=args.workflow_file,
        )
        billing_class = str(result.get("billing_class") or "potentially_billed")
        print(f"::notice title=issue-acceptance-billing::billing_class={billing_class}")
        _write_github_outputs({"billing_class": billing_class}, os.environ.get("GITHUB_OUTPUT"))
        (work_dir / "review-result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        return 0

    if args.command == "publish":
        review_path = work_dir / "review-result.json"
        if review_path.is_file():
            review_result = json.loads(review_path.read_text(encoding="utf-8"))
        elif packet.get("delivery", {}).get("status") == "needs_clarification":
            review_result = {
                "status": "deterministic_status",
                "verdict": "needs_clarification",
                "reason": str(packet["delivery"].get("reason") or "needs_clarification"),
            }
        else:
            review_result = {"status": "unavailable", "reason": "missing_review_result_artifact"}

        github = GitHubClient(token=gh_token)
        try:
            decision = run_publish(
                config=config,
                github=github,
                packet=packet,
                test_evidence=test_evidence,
                review_result=review_result,
                actions_run_url=actions_run_url,
            )
            print(
                f"Publish action={decision.action} verdict={decision.verdict} "
                f"close_completed={decision.close_completed} close_not_planned={decision.close_not_planned}"
            )
            return 0
        except GitHubAPIError as exc:
            print(f"GitHub publish error: {exc}", file=sys.stderr)
            return 1

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
