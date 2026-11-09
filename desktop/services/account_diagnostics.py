"""Allowlisted account error details; never store raw server messages or credentials."""
from datetime import datetime, timezone
from pathlib import Path
import re

from desktop.services.errors import classify_error
from desktop.storage.local import atomic_json


STATUS_PATTERN = re.compile(
    r"(?:\bhttp\s+|\bjson decode fail,\s*|\bresponded with\s*[\"']?)([1-5]\d{2})\b"
    r"|\b([45]\d{2})\s+(?:bad request|unauthorized|forbidden|not found|too many requests|"
    r"internal server error|bad gateway|service unavailable|gateway timeout)\b"
)


def account_failure(error, stage):
    failure = classify_error(error)
    chain, statuses, reasons = [], set(), set()
    current = error
    visited = set()
    while current is not None and id(current) not in visited:
        visited.add(id(current))
        chain.append(type(current).__name__)
        message = str(current).lower()
        statuses.update(int(left or right) for left, right in STATUS_PATTERN.findall(message))
        response = getattr(current, "response", None)
        if response is not None and isinstance(response.status_code, int):
            statuses.add(response.status_code)
        for marker in ("checkpoint_required", "challenge_required", "feedback_required"):
            if marker in message:
                reasons.add(marker)
        if "checkpoint required" in message:
            reasons.add("checkpoint_required")
        if "json decode" in message:
            reasons.add("invalid_json")
        if isinstance(current, KeyError):
            reasons.add("missing_response_field")
        if failure.kind in ("login", "login_response", "unexpected", "network"):
            cause_failure = classify_error(current)
            if cause_failure.kind in ("restricted", "rate_limit", "session_expired"):
                failure = cause_failure
        current = current.__cause__ or (None if current.__suppress_context__ else current.__context__)
    summary = failure.message
    if isinstance(error, KeyError):
        summary = "Instagram's response was missing an expected field. The app could not complete this step."
    if stage == "two_factor" and isinstance(error, ValueError):
        summary = "Two-factor login was cancelled or timed out."
    details = [stage, type(error).__name__]
    if statuses:
        details.append("HTTP " + "/".join(map(str, sorted(statuses))))
    details.extend(sorted(reasons))
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "stage": stage, "kind": failure.kind, "exception_types": chain,
        "http_statuses": sorted(statuses), "reasons": sorted(reasons),
        "message": summary + " [" + "; ".join(details) + "]",
    }


def save_account_diagnostic(sessions, diagnostic):
    root = getattr(sessions, "root", None)
    if root is None:
        return
    atomic_json(Path(root).parent / "diagnostics" / "last-account.json", diagnostic)
