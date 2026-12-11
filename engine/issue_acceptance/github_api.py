"""Pure-stdlib GitHub REST API client, identity verification, revision resolution, and budget ledger."""

from __future__ import annotations

import datetime as dt
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Callable

from .config import PipelineConfig
from .parser import DeliveryRefs, sha256_canonical

REVIEW_MARKER_RE = re.compile(r"<!--\s*issue-acceptance-review:key=([a-zA-Z0-9_-]+)\s*-->")
_HALTED_PLACEHOLDER_HEADER_RE = re.compile(
    r"^##\s+Acceptance re-review:\s*(unavailable|rejected_output|budget_exhausted|stale)\b",
    re.IGNORECASE | re.MULTILINE,
)
_SHA40_RE = re.compile(r"^[0-9a-f]{40}$", re.IGNORECASE)
_TRANSIENT_CODES = {429, 500, 502, 503, 504}
_AUTHORIZED_ASSOCIATIONS = {"OWNER", "MEMBER", "COLLABORATOR"}


class GitHubAPIError(RuntimeError):
    """Raised when a GitHub API request fails unexpectedly."""

    def __init__(self, status: int | None, message: str) -> None:
        super().__init__(message)
        self.status = status


class BudgetLedgerError(RuntimeError):
    """Raised when daily UTC budget ledger history is incomplete, truncated, malformed, or unavailable."""


def _ledger_id(value: Any, label: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise BudgetLedgerError(f"Invalid {label} ID")
    return value


def _ledger_timestamp(value: Any, label: str) -> dt.datetime:
    """Require an explicit timezone before using metadata to exclude a ledger record."""
    if not isinstance(value, str) or not re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?(?:Z|[+-][0-9]{2}:[0-9]{2})",
        value,
    ):
        raise BudgetLedgerError(f"Missing or invalid {label} timestamp")
    try:
        return dt.datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(dt.timezone.utc)
    except (ValueError, OverflowError) as exc:
        raise BudgetLedgerError(f"Invalid {label} timestamp") from exc


class _StrictGitHubRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Block redirects outside api.github.com and strip Authorization headers."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[override]
        parsed = urllib.parse.urlparse(newurl)
        if parsed.scheme.lower() != "https" or (parsed.hostname or "").lower() != "api.github.com":
            raise GitHubAPIError(code, f"Blocked redirect to unapproved host: {parsed.hostname}")
        new_req = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new_req is not None and "Authorization" in new_req.headers:
            new_req.remove_header("Authorization")
        return new_req


@dataclass(frozen=True)
class ActorAuthResult:
    """Authorization decision for an Issue or comment actor."""

    authorized: bool
    actor: str
    actor_type: str
    permission: str
    reason: str


def is_verified_publisher_comment(comment: dict[str, Any], config: PipelineConfig) -> bool:
    """Verify BOTH trusted GitHub identity metadata and the review marker.

    Markers copied into human or unrelated bot comments never match here.
    """
    body = str(comment.get("body") or "")
    if not REVIEW_MARKER_RE.search(body):
        return False

    user = comment.get("user") or {}
    login = str(user.get("login") or "")
    actor_type = str(user.get("type") or "")
    user_id = user.get("id")
    pub = config.publisher_identity

    if actor_type != pub.expected_actor_type:
        return False
    if login != pub.expected_bot_login:
        return False
    if pub.expected_bot_user_id is not None:
        if user_id is None or int(user_id) != pub.expected_bot_user_id:
            return False
    if pub.expected_app_id is not None:
        app_id = (comment.get("performed_via_github_app") or {}).get("id")
        if app_id is None or int(app_id) != pub.expected_app_id:
            return False
    return True


def is_halted_placeholder_comment(comment: dict[str, Any], config: PipelineConfig) -> bool:
    """Identify verified-publisher halted placeholder reports to exclude from model history."""
    if not is_verified_publisher_comment(comment, config):
        return False
    body = str(comment.get("body") or "")
    return bool(_HALTED_PLACEHOLDER_HEADER_RE.search(body))


def extract_review_key_from_comment(comment: dict[str, Any], config: PipelineConfig) -> str | None:
    """Return the review key only if the comment passes verified publisher identity checks."""
    if not is_verified_publisher_comment(comment, config):
        return None
    match = REVIEW_MARKER_RE.search(str(comment.get("body") or ""))
    return match.group(1) if match else None


class GitHubClient:
    """Minimal stdlib GitHub REST API client with pluggable transport for offline testing."""

    def __init__(
        self,
        token: str,
        api_base: str = "https://api.github.com",
        transport: Callable[[str, str, dict[str, str], bytes | None], tuple[int, bytes, dict[str, str]]] | None = None,
        timeout_seconds: int = 30,
    ) -> None:
        parsed = urllib.parse.urlparse(api_base)
        if parsed.scheme.lower() != "https" or (parsed.hostname or "").lower() != "api.github.com":
            raise ValueError(f"Unsupported GitHub API base: {api_base!r}")
        self._token = token
        self._api_base = api_base.rstrip("/")
        self._transport = transport
        self._timeout = timeout_seconds
        self._opener = urllib.request.build_opener(_StrictGitHubRedirectHandler())

    def request_json(
        self,
        method: str,
        path_or_url: str,
        payload: dict[str, Any] | None = None,
        accept: str = "application/vnd.github+json",
    ) -> Any:
        status, raw_bytes, _headers = self._request_raw(method, path_or_url, payload, accept=accept)
        if not raw_bytes:
            return {}
        try:
            return json.loads(raw_bytes.decode("utf-8"))
        except json.JSONDecodeError as exc:
            raise GitHubAPIError(status, f"Malformed JSON from GitHub API: {exc}") from exc

    def _request_raw(
        self,
        method: str,
        path_or_url: str,
        payload: dict[str, Any] | None = None,
        accept: str = "application/vnd.github+json",
    ) -> tuple[int, bytes, dict[str, str]]:
        if path_or_url.startswith("https://"):
            url = path_or_url
            parsed = urllib.parse.urlparse(url)
            if (parsed.hostname or "").lower() != "api.github.com":
                raise GitHubAPIError(None, f"Blocked non-GitHub API URL: {url}")
        else:
            url = f"{self._api_base}/{path_or_url.lstrip('/')}"

        headers = {
            "Accept": accept,
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "ai-check-issue-acceptance/0.4.0",
        }
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        body_bytes = None
        if payload is not None:
            body_bytes = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"

        last_err: Exception | None = None
        for attempt in range(2):
            if self._transport is not None:
                status, data, resp_headers = self._transport(method, url, headers, body_bytes)
                if 200 <= status < 300:
                    return status, data, resp_headers
                if status in _TRANSIENT_CODES and attempt == 0:
                    continue
                raise GitHubAPIError(status, f"GitHub API {method} {url} failed with HTTP {status}")

            req = urllib.request.Request(url, data=body_bytes, headers=headers, method=method)
            try:
                with self._opener.open(req, timeout=self._timeout) as resp:
                    resp_headers = {k.lower(): v for k, v in resp.headers.items()}
                    return resp.status, resp.read(), resp_headers
            except urllib.error.HTTPError as exc:
                err_body = exc.read().decode("utf-8", errors="replace")[:300]
                if exc.code in _TRANSIENT_CODES and attempt == 0:
                    time.sleep(1.0)
                    last_err = exc
                    continue
                raise GitHubAPIError(exc.code, f"GitHub API {method} {url} HTTP {exc.code}: {err_body}") from exc
            except (urllib.error.URLError, TimeoutError) as exc:
                last_err = exc
                if attempt == 0:
                    time.sleep(1.0)
                    continue
                raise GitHubAPIError(None, f"GitHub API {method} {url} transport error: {exc}") from exc

        raise GitHubAPIError(None, f"GitHub API request failed: {last_err}")

    def get_issue(self, owner: str, repo: str, issue_number: int) -> dict[str, Any]:
        return self.request_json("GET", f"/repos/{owner}/{repo}/issues/{issue_number}")

    def fetch_all_comments(self, owner: str, repo: str, issue_number: int, per_page: int = 100) -> list[dict[str, Any]]:
        comments: list[dict[str, Any]] = []
        page = 1
        while page <= 50:
            batch = self.request_json(
                "GET",
                f"/repos/{owner}/{repo}/issues/{issue_number}/comments?per_page={per_page}&page={page}",
            )
            if not isinstance(batch, list) or not batch:
                break
            comments.extend(batch)
            if len(batch) < per_page:
                break
            page += 1
        return comments

    def check_actor_authorized(
        self,
        owner: str,
        repo: str,
        actor: str,
        actor_id: int | None,
        actor_type: str | None,
        config: PipelineConfig,
        author_association: str | None = None,
        event_name: str | None = None,
    ) -> ActorAuthResult:
        """Check whether the event actor is an authorized collaborator/maintainer or allowlisted bot."""
        resolved_type = (actor_type or "User").strip()
        if resolved_type == "Bot":
            for bot in config.authorized_implementation_bots:
                if bot.login == actor and actor_id is not None and int(actor_id) == bot.user_id:
                    return ActorAuthResult(
                        authorized=True,
                        actor=actor,
                        actor_type="Bot",
                        permission="allowlisted_bot",
                        reason="authorized_implementation_bot",
                    )
            return ActorAuthResult(
                authorized=False,
                actor=actor,
                actor_type="Bot",
                permission="none",
                reason="unverified_or_non_allowlisted_bot",
            )

        try:
            perm_data = self.request_json(
                "GET",
                f"/repos/{owner}/{repo}/collaborators/{urllib.parse.quote(actor)}/permission",
            )
        except GitHubAPIError as exc:
            if exc.status == 403:
                if event_name == "workflow_dispatch":
                    return ActorAuthResult(
                        authorized=True,
                        actor=actor,
                        actor_type=resolved_type,
                        permission="workflow_dispatch_write",
                        reason="workflow_dispatch_requires_write_permission",
                    )
                assoc = (author_association or "").strip().upper()
                if assoc in _AUTHORIZED_ASSOCIATIONS:
                    return ActorAuthResult(
                        authorized=True,
                        actor=actor,
                        actor_type=resolved_type,
                        permission=f"association_{assoc.lower()}",
                        reason="author_association_verified",
                    )
                return ActorAuthResult(
                    authorized=False,
                    actor=actor,
                    actor_type=resolved_type,
                    permission="none",
                    reason="author_association_unauthorized",
                )
            if exc.status == 404:
                return ActorAuthResult(
                    authorized=False,
                    actor=actor,
                    actor_type=resolved_type,
                    permission="none",
                    reason=f"permission_lookup_http_{exc.status}",
                )
            raise

        permission = str(perm_data.get("permission") or "none").lower()
        authorized = permission in set(config.authorized_permission_levels)
        return ActorAuthResult(
            authorized=authorized,
            actor=actor,
            actor_type=resolved_type,
            permission=permission,
            reason="write_permission_verified" if authorized else f"insufficient_permission_{permission}",
        )

    def fetch_open_milestones(
        self,
        owner: str,
        repo: str,
        max_milestones: int = 100,
        max_pages: int = 4,
        per_page: int = 50,
    ) -> dict[str, Any]:
        """Paginate all Open Milestones as untrusted roadmap metadata, ignoring Closed Milestones."""
        records: list[dict[str, Any]] = []
        pages_fetched = 0
        truncated = False
        api_error: str | None = None

        try:
            for page in range(1, max_pages + 1):
                batch = self.request_json(
                    "GET",
                    f"/repos/{owner}/{repo}/milestones?state=open&sort=due_on&direction=asc&per_page={per_page}&page={page}",
                )
                pages_fetched += 1
                if not isinstance(batch, list) or not batch:
                    break
                for item in batch:
                    state = str(item.get("state") or "open").lower()
                    if state != "open":
                        continue
                    records.append(
                        {
                            "number": int(item.get("number") or 0),
                            "title": str(item.get("title") or ""),
                            "description": str(item.get("description") or "")[:1000],
                            "state": "open",
                        }
                    )
                    if len(records) >= max_milestones:
                        truncated = True
                        break
                if truncated or len(batch) < per_page:
                    if len(batch) >= per_page and page == max_pages:
                        truncated = True
                    break
        except GitHubAPIError as exc:
            api_error = f"milestone_api_error:{exc.status or 'transport'}"

        snapshot_digest = (
            sha256_canonical(records) if api_error is None else ""
        )
        return {
            "records": records,
            "count": len(records),
            "pages_fetched": pages_fetched,
            "truncated": truncated,
            "api_error": api_error,
            "snapshot_digest": snapshot_digest,
        }

    def fetch_historical_issues(
        self,
        owner: str,
        repo: str,
        exclude_issue_number: int,
        max_issues: int = 200,
        max_pages: int = 4,
        per_page: int = 50,
    ) -> dict[str, Any]:
        """Fetch bounded Open and Closed repository Issues for duplicate triage."""
        records: list[dict[str, Any]] = []
        pages_fetched = 0
        truncated = False
        oldest_updated: str | None = None
        newest_updated: str | None = None

        for page in range(1, max_pages + 1):
            batch = self.request_json(
                "GET",
                f"/repos/{owner}/{repo}/issues?state=all&sort=updated&direction=desc&per_page={per_page}&page={page}",
            )
            pages_fetched += 1
            if not isinstance(batch, list) or not batch:
                break
            for item in batch:
                if "pull_request" in item:
                    continue
                number = int(item.get("number") or 0)
                if number == exclude_issue_number:
                    continue
                updated = str(item.get("updated_at") or "")
                if updated:
                    if newest_updated is None or updated > newest_updated:
                        newest_updated = updated
                    if oldest_updated is None or updated < oldest_updated:
                        oldest_updated = updated
                records.append(
                    {
                        "number": number,
                        "state": str(item.get("state") or "open"),
                        "title": str(item.get("title") or ""),
                        "url": str(item.get("html_url") or f"https://github.com/{owner}/{repo}/issues/{number}"),
                        "body_excerpt": str(item.get("body") or "")[:600],
                        "updated_at": updated,
                    }
                )
                if len(records) >= max_issues:
                    truncated = True
                    break
            if truncated or len(batch) < per_page:
                if len(batch) >= per_page and page == max_pages:
                    truncated = True
                break

        return {
            "records": records,
            "examined_count": len(records),
            "pages_fetched": pages_fetched,
            "per_page": per_page,
            "max_issues": max_issues,
            "truncated": truncated,
            "oldest_updated_at": oldest_updated,
            "newest_updated_at": newest_updated,
        }

    def resolve_candidate_revisions(
        self,
        owner: str,
        repo: str,
        delivery_refs: DeliveryRefs,
        default_branch: str = "main",
    ) -> dict[str, Any]:
        """Resolve exact base/head SHAs and collect diff/commit facts, or return commitless/needs_clarification."""
        if delivery_refs.has_conflict:
            return {
                "status": "needs_clarification",
                "reason": delivery_refs.conflict_reason or "Conflicting delivery references",
                "base_sha": None,
                "head_sha": None,
                "pull_request": None,
                "changed_files": [],
                "commit_messages": [],
                "diff_text": "",
                "pr_body": "",
            }

        latest_req = delivery_refs.requests[-1] if delivery_refs.requests else {}
        req_head = str(latest_req.get("head_sha") or "").strip().lower()
        req_base = str(latest_req.get("base_sha") or "").strip().lower()
        pr_number = latest_req.get("pull_request")
        if not isinstance(pr_number, int) and delivery_refs.pr_numbers:
            pr_number = delivery_refs.pr_numbers[-1]

        if not req_head and not isinstance(pr_number, int):
            if delivery_refs.short_shas:
                return {
                    "status": "needs_clarification",
                    "reason": f"Ambiguous short SHA reference(s) without full 40-char SHA: {', '.join(delivery_refs.short_shas)}",
                    "base_sha": None,
                    "head_sha": None,
                    "pull_request": None,
                    "changed_files": [],
                    "commit_messages": [],
                    "diff_text": "",
                    "pr_body": "",
                }
            return {
                "status": "commitless",
                "reason": "No commits or PR linked yet; Issue-level triage only.",
                "base_sha": None,
                "head_sha": None,
                "pull_request": None,
                "changed_files": [],
                "commit_messages": [],
                "diff_text": "",
                "pr_body": "",
            }

        pr_body = ""
        if isinstance(pr_number, int) and pr_number > 0:
            try:
                pr_data = self.request_json("GET", f"/repos/{owner}/{repo}/pulls/{pr_number}")
            except GitHubAPIError as exc:
                return {
                    "status": "needs_clarification",
                    "reason": f"Referenced PR #{pr_number} could not be loaded ({exc})",
                    "base_sha": None,
                    "head_sha": None,
                    "pull_request": pr_number,
                    "changed_files": [],
                    "commit_messages": [],
                    "diff_text": "",
                    "pr_body": "",
                }
            pr_head_sha = str(((pr_data.get("head") or {}).get("sha")) or "").lower()
            pr_base_sha = str(((pr_data.get("base") or {}).get("sha")) or "").lower()
            pr_merged = bool(pr_data.get("merged"))
            pr_merge_sha = str(pr_data.get("merge_commit_sha") or "").lower() if pr_merged else ""
            head_repo_full = str((((pr_data.get("head") or {}).get("repo")) or {}).get("full_name") or "")
            if head_repo_full and head_repo_full.lower() != f"{owner}/{repo}".lower():
                return {
                    "status": "needs_clarification",
                    "reason": f"Cross-repository fork PR #{pr_number} ({head_repo_full}) is not authorized for automated candidate checkout",
                    "base_sha": pr_base_sha or None,
                    "head_sha": None,
                    "pull_request": pr_number,
                    "changed_files": [],
                    "commit_messages": [],
                    "diff_text": "",
                    "pr_body": "",
                }
            allowed_pr_heads = {s for s in (pr_head_sha, pr_merge_sha) if s}
            if req_head and allowed_pr_heads and req_head not in allowed_pr_heads:
                return {
                    "status": "needs_clarification",
                    "reason": f"Requested head_sha {req_head} does not match PR #{pr_number} head {pr_head_sha}",
                    "base_sha": pr_base_sha or None,
                    "head_sha": None,
                    "pull_request": pr_number,
                    "changed_files": [],
                    "commit_messages": [],
                    "diff_text": "",
                    "pr_body": "",
                }
            req_head = req_head or pr_head_sha
            req_base = req_base or pr_base_sha
            pr_body = str(pr_data.get("body") or "")

        if not _SHA40_RE.fullmatch(req_head):
            return {
                "status": "needs_clarification",
                "reason": f"Candidate head_sha is not a valid 40-character SHA: {req_head!r}",
                "base_sha": req_base or None,
                "head_sha": None,
                "pull_request": pr_number if isinstance(pr_number, int) else None,
                "changed_files": [],
                "commit_messages": [],
                "diff_text": "",
                "pr_body": pr_body,
            }

        try:
            head_commit = self.request_json("GET", f"/repos/{owner}/{repo}/commits/{req_head}")
        except GitHubAPIError as exc:
            return {
                "status": "needs_clarification",
                "reason": f"Candidate commit {req_head} does not exist on {owner}/{repo}: {exc}",
                "base_sha": req_base or None,
                "head_sha": None,
                "pull_request": pr_number if isinstance(pr_number, int) else None,
                "changed_files": [],
                "commit_messages": [],
                "diff_text": "",
                "pr_body": pr_body,
            }

        if not req_base:
            parents = head_commit.get("parents") or []
            if parents and parents[0].get("sha"):
                req_base = str(parents[0]["sha"]).lower()
            else:
                branch_data = self.request_json("GET", f"/repos/{owner}/{repo}/branches/{default_branch}")
                req_base = str(((branch_data.get("commit") or {}).get("sha")) or "").lower()

        if not _SHA40_RE.fullmatch(req_base):
            return {
                "status": "needs_clarification",
                "reason": "Unable to resolve a valid 40-character base_sha",
                "base_sha": None,
                "head_sha": None,
                "pull_request": pr_number if isinstance(pr_number, int) else None,
                "changed_files": [],
                "commit_messages": [],
                "diff_text": "",
                "pr_body": pr_body,
            }

        try:
            compare = self.request_json("GET", f"/repos/{owner}/{repo}/compare/{req_base}...{req_head}")
        except GitHubAPIError as exc:
            return {
                "status": "needs_clarification",
                "reason": f"Could not compare {req_base}...{req_head}: {exc}",
                "base_sha": req_base,
                "head_sha": req_head,
                "pull_request": pr_number if isinstance(pr_number, int) else None,
                "changed_files": [],
                "commit_messages": [],
                "diff_text": "",
                "pr_body": pr_body,
            }

        files = compare.get("files") or []
        changed_files = [str(f.get("filename") or "") for f in files if f.get("filename")]
        diff_chunks = []
        for f in files[:30]:
            fname = str(f.get("filename") or "")
            patch = str(f.get("patch") or "")
            diff_chunks.append(f"--- {fname} ({f.get('status', 'modified')}) ---\n{patch[:1500]}")
        commit_messages = [
            f"{str(c.get('sha') or '')[:12]}: {str(((c.get('commit') or {}).get('message')) or '')[:300]}"
            for c in (compare.get("commits") or [])[:25]
        ]

        return {
            "status": "resolved",
            "reason": "exact_shas_verified",
            "base_sha": req_base,
            "head_sha": req_head,
            "pull_request": pr_number if isinstance(pr_number, int) else None,
            "changed_files": changed_files,
            "commit_messages": commit_messages,
            "diff_text": "\n".join(diff_chunks),
            "pr_body": pr_body,
        }

    def _is_confirmed_non_billed_job(
        self,
        owner: str,
        repo: str,
        job: dict[str, Any],
        max_pages: int = 5,
        per_page: int = 50,
    ) -> bool:
        """Paginate check-run annotations for deterministic billing_class=non_billed.

        Fails closed (returns False -> counted conservatively as billed) if annotations
        cannot be loaded, are truncated at max_pages, are empty, or contain anything other
        than billing_class=non_billed.
        """
        job_id = job.get("id")
        if not job_id:
            return False
        found_classes: set[str] = set()
        for page in range(1, max_pages + 1):
            try:
                batch = self.request_json(
                    "GET",
                    f"/repos/{owner}/{repo}/check-runs/{int(job_id)}/annotations?per_page={per_page}&page={page}",
                )
            except GitHubAPIError:
                return False
            if not isinstance(batch, list):
                return False
            for ann in batch:
                if not isinstance(ann, dict):
                    continue
                if str(ann.get("title") or "").strip() == "issue-acceptance-billing":
                    msg = str(ann.get("message") or "").strip()
                    if msg in {"billing_class=non_billed", "billing_class=potentially_billed"}:
                        found_classes.add(msg)
            if len(batch) < per_page:
                break
            if page == max_pages:
                return False
        return found_classes == {"billing_class=non_billed"}

    def _paginate_counted_collection(
        self,
        path_builder: Callable[[int], str],
        list_key: str,
        label: str,
        per_page: int,
        max_pages: int,
    ) -> list[dict[str, Any]]:
        """Paginate a GitHub Actions collection and fail closed on truncation or total_count mismatch."""
        items: list[dict[str, Any]] = []
        seen_keys: set[tuple[Any, ...]] = set()
        expected_total: int | None = None

        for page in range(1, max_pages + 1):
            resp = self.request_json("GET", path_builder(page))
            if not isinstance(resp, dict):
                raise BudgetLedgerError(f"Malformed {label} response on page {page}: expected JSON object")
            batch = resp.get(list_key)
            if not isinstance(batch, list):
                raise BudgetLedgerError(f"Malformed {label} response on page {page}: missing list '{list_key}'")
            if "total_count" in resp and resp.get("total_count") is not None:
                tc = resp["total_count"]
                if not isinstance(tc, int) or isinstance(tc, bool) or tc < 0:
                    raise BudgetLedgerError(f"Invalid total_count in {label} response on page {page}: {tc!r}")
                expected_total = tc if expected_total is None else max(expected_total, tc)

            added_this_page = 0
            for idx, item in enumerate(batch):
                if not isinstance(item, dict):
                    raise BudgetLedgerError(f"Malformed item in {label} page {page}: expected JSON object")
                item_id = item.get("id")
                dedup_key: tuple[Any, ...] = (
                    ("id", int(item_id))
                    if isinstance(item_id, int) and not isinstance(item_id, bool)
                    else ("pos", page, idx)
                )
                if dedup_key not in seen_keys:
                    seen_keys.add(dedup_key)
                    items.append(item)
                    added_this_page += 1

            if not batch or added_this_page == 0:
                break
            if expected_total is not None and len(items) >= expected_total:
                break
            if expected_total is None and len(batch) < per_page:
                break
            if page == max_pages:
                raise BudgetLedgerError(
                    f"{label} pagination reached max_pages={max_pages} with {len(items)} item(s)"
                    + (f" of expected total_count={expected_total}" if expected_total is not None else "")
                )

        if expected_total is not None and len(items) < expected_total:
            raise BudgetLedgerError(
                f"Incomplete {label} history: collected {len(items)} item(s) but total_count={expected_total}"
            )
        return items

    def _fetch_all_workflow_runs_for_day(
        self,
        owner: str,
        repo: str,
        workflow_file: str,
        utc_date: str,
        per_page: int = 100,
        max_pages: int = 10,
    ) -> list[dict[str, Any]]:
        encoded_wf = urllib.parse.quote(workflow_file)
        return self._paginate_counted_collection(
            path_builder=lambda page: (
                f"/repos/{owner}/{repo}/actions/workflows/{encoded_wf}/runs"
                f"?created=>={utc_date}T00:00:00Z&per_page={per_page}&page={page}"
            ),
            list_key="workflow_runs",
            label="workflow_runs",
            per_page=per_page,
            max_pages=max_pages,
        )

    def _fetch_all_jobs_for_run(
        self,
        owner: str,
        repo: str,
        run_id: int,
        per_page: int = 100,
        max_pages: int = 10,
    ) -> list[dict[str, Any]]:
        return self._paginate_counted_collection(
            path_builder=lambda page: f"/repos/{owner}/{repo}/actions/runs/{run_id}/jobs?per_page={per_page}&page={page}",
            list_key="jobs",
            label=f"run_{run_id}_jobs",
            per_page=per_page,
            max_pages=max_pages,
        )

    def count_utc_day_paid_reviews(
        self,
        owner: str,
        repo: str,
        workflow_file: str,
        current_run_id: int | None,
        utc_date: str,
        billing_classifier: Callable[[dict[str, Any]], str | None] | None = None,
        max_run_pages: int = 10,
        max_job_pages: int = 10,
    ) -> int:
        """Count all prior review jobs in the UTC day, failing closed on incomplete history."""
        runs = self._fetch_all_workflow_runs_for_day(
            owner,
            repo,
            workflow_file,
            utc_date,
            per_page=100,
            max_pages=max_run_pages,
        )
        started_reviews = 0
        for run in runs:
            run_id = _ledger_id(run.get("id"), "workflow run")
            if current_run_id is not None and run_id == int(current_run_id):
                continue
            created_at = _ledger_timestamp(run.get("created_at"), "workflow run created_at")
            if created_at.date().isoformat() != utc_date:
                continue
            jobs = self._fetch_all_jobs_for_run(
                owner,
                repo,
                run_id,
                per_page=100,
                max_pages=max_job_pages,
            )
            for job in jobs:
                _ledger_id(job.get("id"), "workflow job")
                job_name = job.get("name")
                if not isinstance(job_name, str) or not job_name.strip():
                    raise BudgetLedgerError("Missing or invalid workflow job name")
                if job_name != "review" and not job_name.endswith("/ review"):
                    continue
                status = job.get("status")
                if not isinstance(status, str) or status not in {
                    "queued", "waiting", "pending", "requested", "in_progress", "completed"
                }:
                    raise BudgetLedgerError("Missing or invalid review job status")
                conclusion = job.get("conclusion")
                if conclusion is not None and (not isinstance(conclusion, str) or not conclusion):
                    raise BudgetLedgerError("Invalid review job conclusion")
                if status != "completed" and conclusion is not None:
                    raise BudgetLedgerError("Conflicting review job status and conclusion")
                started_at = job.get("started_at")
                if started_at is not None:
                    _ledger_timestamp(started_at, "review job started_at")
                if status == "completed" and conclusion == "skipped":
                    continue
                if status in {"in_progress", "completed"} or started_at is not None:
                    if status == "completed":
                        if billing_classifier is not None:
                            if billing_classifier(job) == "non_billed":
                                continue
                        elif self._is_confirmed_non_billed_job(owner, repo, job):
                            continue
                    started_reviews += 1
        return started_reviews

    def post_comment(
        self,
        owner: str,
        repo: str,
        issue_number: int,
        body: str,
    ) -> dict[str, Any]:
        """Post a new follow-up comment in append mode."""
        return self.request_json(
            "POST",
            f"/repos/{owner}/{repo}/issues/{issue_number}/comments",
            payload={"body": body},
        )

    def upsert_summary_comment(
        self,
        owner: str,
        repo: str,
        issue_number: int,
        body: str,
        config: PipelineConfig,
    ) -> dict[str, Any]:
        """Create or update the single verified-publisher summary comment, reconciling timeouts."""
        comments = self.fetch_all_comments(owner, repo, issue_number)
        existing = [c for c in comments if is_verified_publisher_comment(c, config)]
        target_comment_id = int(existing[-1]["id"]) if existing else None

        try:
            if target_comment_id is not None:
                return self.request_json(
                    "PATCH",
                    f"/repos/{owner}/{repo}/issues/comments/{target_comment_id}",
                    payload={"body": body},
                )
            return self.request_json(
                "POST",
                f"/repos/{owner}/{repo}/issues/{issue_number}/comments",
                payload={"body": body},
            )
        except GitHubAPIError as exc:
            if exc.status is None or exc.status >= 500:
                refreshed = self.fetch_all_comments(owner, repo, issue_number)
                for c in reversed(refreshed):
                    if is_verified_publisher_comment(c, config) and str(c.get("body") or "") == body:
                        return c
            raise

    def close_issue_as_completed(self, owner: str, repo: str, issue_number: int) -> dict[str, Any]:
        """Close an Issue solely with state_reason='completed'."""
        return self.request_json(
            "PATCH",
            f"/repos/{owner}/{repo}/issues/{issue_number}",
            payload={"state": "closed", "state_reason": "completed"},
        )

    def close_issue_as_not_planned(self, owner: str, repo: str, issue_number: int) -> dict[str, Any]:
        """Close an off-roadmap Issue solely with state_reason='not_planned'."""
        return self.request_json(
            "PATCH",
            f"/repos/{owner}/{repo}/issues/{issue_number}",
            payload={"state": "closed", "state_reason": "not_planned"},
        )
