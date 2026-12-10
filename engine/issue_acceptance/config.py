"""Configuration loading and validation for the reusable Issue acceptance pipeline."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

DEFAULT_PROVIDER_NAME = "deepseek"
DEFAULT_MODEL = "deepseek-flash"
DEFAULT_ENDPOINT = "https://api.deepseek.com/chat/completions"
DEFAULT_ALLOWED_HOSTS = ("api.deepseek.com",)
DEFAULT_API_KEY_SECRET = "DEEPSEEK_API_KEY"
DEFAULT_THINKING_MAX_OUTPUT_TOKENS = 8192


class ConfigError(ValueError):
    """Raised when non-secret pipeline configuration is invalid or unverifiable."""


@dataclass(frozen=True)
class ProviderConfig:
    """Model provider connection and policy settings (without secrets)."""

    name: str
    model: str
    endpoint: str
    allowed_hosts: tuple[str, ...]
    api_key_secret_name: str
    data_sharing_approved: bool
    thinking_mode: bool = True


@dataclass(frozen=True)
class BudgetConfig:
    """Per-review and daily aggregate budget limits."""

    max_primary_calls_per_review: int
    max_retries_per_review: int
    timeout_seconds: int
    max_input_tokens: int
    max_output_tokens: int
    max_cost_usd_per_review: float
    daily_budget_usd: float
    accounting_period: str
    conservative_max_paid_reviews_per_day: int


@dataclass(frozen=True)
class CorpusConfig:
    """Pagination and size limits for historical Open+Closed Issue and Milestone lookup."""

    max_historical_issues: int
    max_pages: int
    per_page: int
    max_open_milestones: int = 100
    milestone_max_pages: int = 4
    milestone_per_page: int = 50


@dataclass(frozen=True)
class PublisherIdentityConfig:
    """Trusted GitHub identity metadata required to trust review markers."""

    expected_bot_login: str
    expected_bot_user_id: int | None
    expected_actor_type: str
    expected_app_id: int | None


@dataclass(frozen=True)
class AuthorizedBot:
    """Explicitly allowlisted implementation bot identity."""

    login: str
    user_id: int
    actor_type: str = "Bot"


@dataclass(frozen=True)
class PipelineConfig:
    """Top-level validated pipeline configuration."""

    repository: str
    default_branch: str
    review_scope: str
    authorized_permission_levels: tuple[str, ...]
    authorized_implementation_bots: tuple[AuthorizedBot, ...]
    external_contributor_policy: str
    coalesce_per_issue: bool
    comment_mode: str
    auto_close_completed: bool
    auto_close_not_planned: bool
    auto_close_duplicates: bool
    provider: ProviderConfig
    budget: BudgetConfig
    corpus: CorpusConfig
    publisher_identity: PublisherIdentityConfig
    reviewer_version: str
    disabled: bool = False
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def owner_repo(self) -> tuple[str, str]:
        owner, repo = self.repository.split("/", 1)
        return owner, repo


def validate_https_endpoint(endpoint: str, allowed_hosts: tuple[str, ...]) -> None:
    """Validate that an API endpoint uses HTTPS and targets an allowlisted host."""
    parsed = urlparse(endpoint.strip())
    if parsed.scheme.lower() != "https" or not parsed.netloc:
        raise ConfigError(f"Endpoint must be a valid https:// URL: {endpoint!r}")
    host = (parsed.hostname or "").lower()
    allowed = {h.strip().lower() for h in allowed_hosts if h.strip()}
    if not host or host not in allowed:
        raise ConfigError(f"Endpoint host {host!r} is not in allowed_hosts {sorted(allowed)}")


def _non_empty_env(environ: dict[str, str], key: str) -> str:
    """Return stripped env value or empty string so unset vars fall back cleanly to config.json."""
    return str(environ.get(key) or "").strip()


def _parse_optional_int(value: str | int | None, label: str) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool):
        raise ConfigError(f"{label} must be an integer, not bool")
    if isinstance(value, int):
        return value
    raw = str(value).strip()
    if not raw or raw.lower() == "null":
        return None
    try:
        return int(raw)
    except ValueError as exc:
        raise ConfigError(f"Invalid integer for {label}: {value!r}") from exc


def _parse_bool(value: str | bool) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def load_config(
    config_path: Path | str,
    env: dict[str, str] | None = None,
) -> PipelineConfig:
    """Load, override with non-empty approved env vars, and validate config."""
    environ = dict(os.environ) if env is None else env
    path = Path(config_path)
    if not path.is_file():
        raise ConfigError(f"Configuration file not found: {path}")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ConfigError(f"Invalid JSON in configuration file {path}: {exc}") from exc

    if not isinstance(raw, dict):
        raise ConfigError("Root configuration must be a JSON object")

    repository = str(raw.get("repository", "")).strip()
    if "/" not in repository:
        raise ConfigError(f"Invalid repository identifier: {repository!r}")

    if raw.get("auto_close_duplicates", False) is not False:
        raise ConfigError("auto_close_duplicates must always be false")

    prov_raw = raw.get("provider") or {}
    provider_name = str(prov_raw.get("name") or "").strip() or DEFAULT_PROVIDER_NAME
    model = _non_empty_env(environ, "ISSUE_REVIEW_MODEL") or str(prov_raw.get("model") or "").strip() or DEFAULT_MODEL
    endpoint = (
        _non_empty_env(environ, "ISSUE_REVIEW_API_ENDPOINT")
        or str(prov_raw.get("endpoint") or "").strip()
        or DEFAULT_ENDPOINT
    )

    hosts_override = _non_empty_env(environ, "ISSUE_REVIEW_ALLOWED_HOSTS")
    if hosts_override:
        allowed_hosts = tuple(h.strip().lower() for h in hosts_override.split(",") if h.strip())
    else:
        raw_hosts = [str(h).strip().lower() for h in prov_raw.get("allowed_hosts", []) if str(h).strip()]
        allowed_hosts = tuple(raw_hosts) if raw_hosts else DEFAULT_ALLOWED_HOSTS
    validate_https_endpoint(endpoint, allowed_hosts)

    thinking_mode = bool(prov_raw.get("thinking_mode", model == DEFAULT_MODEL))
    provider = ProviderConfig(
        name=provider_name,
        model=model,
        endpoint=endpoint,
        allowed_hosts=allowed_hosts,
        api_key_secret_name=str(prov_raw.get("api_key_secret_name") or "").strip() or DEFAULT_API_KEY_SECRET,
        data_sharing_approved=bool(prov_raw.get("data_sharing_approved", False)),
        thinking_mode=thinking_mode,
    )

    bud_raw = raw.get("budget") or {}
    default_out_tokens = DEFAULT_THINKING_MAX_OUTPUT_TOKENS if thinking_mode else 4096
    budget = BudgetConfig(
        max_primary_calls_per_review=int(bud_raw.get("max_primary_calls_per_review", 1)),
        max_retries_per_review=int(bud_raw.get("max_retries_per_review", 1)),
        timeout_seconds=int(bud_raw.get("timeout_seconds", 60)),
        max_input_tokens=int(bud_raw.get("max_input_tokens", 24000)),
        max_output_tokens=int(bud_raw.get("max_output_tokens", default_out_tokens)),
        max_cost_usd_per_review=float(bud_raw.get("max_cost_usd_per_review", 0.10)),
        daily_budget_usd=float(bud_raw.get("daily_budget_usd", 1.00)),
        accounting_period=str(bud_raw.get("accounting_period", "utc_day")),
        conservative_max_paid_reviews_per_day=int(bud_raw.get("conservative_max_paid_reviews_per_day", 10)),
    )
    if budget.max_primary_calls_per_review < 1 or budget.max_retries_per_review < 0:
        raise ConfigError("Invalid budget call/retry limits")
    if budget.daily_budget_usd <= 0 or budget.max_cost_usd_per_review <= 0:
        raise ConfigError("Budget dollar limits must be positive")
    if budget.max_output_tokens < 256:
        raise ConfigError("budget.max_output_tokens must be >= 256")

    corp_raw = raw.get("corpus") or {}
    corpus = CorpusConfig(
        max_historical_issues=int(corp_raw.get("max_historical_issues", 200)),
        max_pages=int(corp_raw.get("max_pages", 4)),
        per_page=int(corp_raw.get("per_page", 50)),
        max_open_milestones=int(corp_raw.get("max_open_milestones", 100)),
        milestone_max_pages=int(corp_raw.get("milestone_max_pages", 4)),
        milestone_per_page=int(corp_raw.get("milestone_per_page", 50)),
    )

    pub_raw = raw.get("publisher_identity") or {}
    pub_login = _non_empty_env(environ, "ISSUE_REVIEW_PUBLISHER_LOGIN") or str(pub_raw.get("expected_bot_login", "")).strip()
    raw_user_id = _non_empty_env(environ, "ISSUE_REVIEW_PUBLISHER_USER_ID")
    raw_app_id = _non_empty_env(environ, "ISSUE_REVIEW_PUBLISHER_APP_ID")
    pub_user_id = _parse_optional_int(
        raw_user_id if raw_user_id else pub_raw.get("expected_bot_user_id"),
        "publisher_identity.expected_bot_user_id",
    )
    pub_app_id = _parse_optional_int(
        raw_app_id if raw_app_id else pub_raw.get("expected_app_id"),
        "publisher_identity.expected_app_id",
    )
    pub_actor_type = str(pub_raw.get("expected_actor_type", "Bot")).strip()
    if not pub_login or not pub_actor_type or (pub_user_id is None and pub_app_id is None):
        raise ConfigError(
            "publisher_identity must specify expected_bot_login, expected_actor_type, "
            "and at least one immutable ID (expected_bot_user_id or expected_app_id)"
        )
    publisher_identity = PublisherIdentityConfig(
        expected_bot_login=pub_login,
        expected_bot_user_id=pub_user_id,
        expected_actor_type=pub_actor_type,
        expected_app_id=pub_app_id,
    )

    bots = []
    for item in raw.get("authorized_implementation_bots", []):
        if isinstance(item, dict) and item.get("login") and item.get("user_id") is not None:
            bots.append(
                AuthorizedBot(
                    login=str(item["login"]),
                    user_id=int(item["user_id"]),
                    actor_type=str(item.get("actor_type", "Bot")),
                )
            )

    ext_policy = str(raw.get("external_contributor_policy", "silent_wait")).strip().lower()
    if ext_policy not in {"silent_wait", "static_notice"}:
        raise ConfigError(f"Unsupported external_contributor_policy: {ext_policy!r}")

    comment_mode = str(raw.get("comment_mode", "single_summary")).strip().lower()
    if comment_mode not in {"single_summary", "append"}:
        raise ConfigError(f"Unsupported comment_mode: {comment_mode!r}")

    auto_close_raw = _non_empty_env(environ, "ISSUE_REVIEW_AUTO_CLOSE_COMPLETED")
    auto_close_completed = (
        _parse_bool(auto_close_raw)
        if auto_close_raw
        else bool(raw.get("auto_close_completed", False))
    )
    auto_close_np_raw = _non_empty_env(environ, "ISSUE_REVIEW_AUTO_CLOSE_NOT_PLANNED")
    auto_close_not_planned = (
        _parse_bool(auto_close_np_raw)
        if auto_close_np_raw
        else bool(raw.get("auto_close_not_planned", False))
    )
    disabled_raw = _non_empty_env(environ, "ISSUE_REVIEW_DISABLED")
    disabled = _parse_bool(disabled_raw) if disabled_raw else bool(raw.get("disabled", False))

    return PipelineConfig(
        repository=repository,
        default_branch=str(raw.get("default_branch", "main")).strip() or "main",
        review_scope=str(raw.get("review_scope", "all_issues_and_non_bot_comments")),
        authorized_permission_levels=tuple(
            str(x).strip().lower() for x in raw.get("authorized_permission_levels", ["admin", "maintain", "write"])
        ),
        authorized_implementation_bots=tuple(bots),
        external_contributor_policy=ext_policy,
        coalesce_per_issue=bool(raw.get("coalesce_per_issue", True)),
        comment_mode=comment_mode,
        auto_close_completed=auto_close_completed,
        auto_close_not_planned=auto_close_not_planned,
        auto_close_duplicates=False,
        provider=provider,
        budget=budget,
        corpus=corpus,
        publisher_identity=publisher_identity,
        reviewer_version=str(raw.get("reviewer_version", "0.4.0")),
        disabled=disabled,
        extra={
            k: v
            for k, v in raw.items()
            if k
            not in {
                "repository",
                "default_branch",
                "review_scope",
                "authorized_permission_levels",
                "authorized_implementation_bots",
                "external_contributor_policy",
                "coalesce_per_issue",
                "comment_mode",
                "auto_close_completed",
                "auto_close_not_planned",
                "auto_close_duplicates",
                "provider",
                "budget",
                "corpus",
                "publisher_identity",
                "reviewer_version",
                "disabled",
            }
        },
    )
