"""Concrete HTTP providers for reputation and isolated page inspection."""

from __future__ import annotations

import re
from typing import Any, Mapping, Optional
from urllib.parse import urlsplit, urlunsplit

from .models import EvidenceItem
from .tools import ReputationRecord, ReputationVerdict, SandboxRecord


class GoogleSafeBrowsingProvider:
    """Google Safe Browsing v5 URL search adapter.

    A no-match response is deliberately mapped to UNKNOWN rather than BENIGN.
    """

    endpoint = "https://safebrowsing.googleapis.com/v5/urls:search"

    def __init__(
        self,
        api_key: str,
        *,
        timeout_seconds: float = 8.0,
        client: Optional[Any] = None,
    ) -> None:
        if not api_key.strip():
            raise ValueError("Google Safe Browsing API key is required")
        self._api_key = api_key
        self._client = client or _new_http_client(timeout_seconds)

    def lookup(self, url: str) -> ReputationRecord:
        response = self._client.get(
            self.endpoint,
            params=[("urls", url), ("key", self._api_key)],
        )
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, Mapping):
            raise ValueError("Safe Browsing returned an invalid response")
        raw_threats = payload.get("threats") or []
        threats = (
            [item for item in raw_threats if isinstance(item, Mapping)]
            if isinstance(raw_threats, list)
            else []
        )
        threat_types = sorted(
            {
                _clean_text(threat_type, 100)
                for item in threats
                for threat_type in (
                    item.get("threatTypes")
                    if isinstance(item.get("threatTypes"), list)
                    else []
                )
                if _clean_text(threat_type, 100)
            }
        )
        verdict = ReputationVerdict.MALICIOUS if threats else ReputationVerdict.UNKNOWN
        return ReputationRecord(
            verdict,
            "google-safe-browsing-v5",
            tuple(threat_types[:20]),
        )


class SandboxHTTPProvider:
    """HTTP client for the separately deployed Playwright sandbox worker."""

    def __init__(
        self,
        base_url: str,
        *,
        shared_secret: str = "",
        timeout_seconds: float = 20.0,
        client: Optional[Any] = None,
    ) -> None:
        if not base_url.strip():
            raise ValueError("Sandbox base URL is required")
        parsed = urlsplit(base_url)
        if (
            parsed.scheme.lower() not in {"http", "https"}
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("Sandbox base URL must be an HTTP(S) service URL")
        self._base_url = base_url.rstrip("/")
        self._secret = shared_secret
        self._client = client or _new_http_client(timeout_seconds)

    def inspect(self, url: str) -> SandboxRecord:
        headers = {"X-Sandbox-Token": self._secret} if self._secret else {}
        response = self._client.post(
            f"{self._base_url}/inspect",
            json={"url": url},
            headers=headers,
        )
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, Mapping):
            raise ValueError("Sandbox worker returned an invalid response")

        evidence = []
        raw_evidence = payload.get("evidence")
        if not isinstance(raw_evidence, list):
            raw_evidence = []
        for item in raw_evidence[:50]:
            if not isinstance(item, Mapping):
                continue
            evidence.append(
                EvidenceItem(
                    source=_clean_text(item.get("source"), 100) or "sandbox_page",
                    code=_clean_text(item.get("code"), 100) or "sandbox_observation",
                    severity=_safe_severity(item.get("severity")),
                    description=(
                        _clean_text(item.get("description"), 500)
                        or "The sandbox recorded a bounded page observation."
                    ),
                )
            )

        status = _clean_text(payload.get("status"), 20).lower()
        if status not in {"ok", "blocked", "error", "timeout", "unknown"}:
            status = "error"
        safe_details = {
            "http_status": _optional_int(payload.get("http_status"), 100, 599),
            "title": _clean_text(payload.get("title"), 300),
            "redirect_chain": _safe_url_list(payload.get("redirect_chain"), 8),
            "password_field_count": _bounded_nonnegative_int(
                payload.get("password_field_count"), 1000
            ),
            "form_count": _bounded_nonnegative_int(payload.get("form_count"), 1000),
            "cross_domain_form_actions": _safe_text_list(
                payload.get("cross_domain_form_actions"), 20, 253
            ),
            "external_domains": _safe_text_list(
                payload.get("external_domains"), 30, 253
            ),
            "blocked_request_count": _bounded_nonnegative_int(
                payload.get("blocked_request_count"), 100000
            ),
            "visible_text_excerpt": _clean_text(
                payload.get("visible_text_excerpt"), 4000
            ),
        }
        final_url = payload.get("final_url")
        return SandboxRecord(
            status=status,
            final_url=(
                _sanitise_url_for_output(final_url)
                if isinstance(final_url, str)
                else None
            ),
            evidence=tuple(evidence),
            details=safe_details,
        )


def _new_http_client(timeout_seconds: float) -> Any:
    """Load httpx only when a live provider is actually configured."""

    import httpx

    return httpx.Client(timeout=timeout_seconds, follow_redirects=False)


def _clean_text(value: Any, limit: int) -> str:
    text = str(value) if value is not None else ""
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", text)
    return " ".join(text.split())[:limit]


def _safe_severity(value: Any) -> str:
    severity = _clean_text(value, 20).lower()
    return (
        severity
        if severity in {"info", "low", "medium", "high", "unknown"}
        else "unknown"
    )


def _bounded_nonnegative_int(value: Any, maximum: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError, OverflowError):
        return 0
    return max(0, min(maximum, number))


def _optional_int(value: Any, minimum: int, maximum: int) -> Optional[int]:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = int(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if minimum <= number <= maximum else None


def _safe_text_list(value: Any, count: int, text_limit: int) -> list[str]:
    if not isinstance(value, list):
        return []
    result = []
    for item in value[:count]:
        text = _clean_text(item, text_limit)
        if text:
            result.append(text)
    return result


def _safe_url_list(value: Any, count: int) -> list[str]:
    if not isinstance(value, list):
        return []
    return [
        sanitised
        for item in value[:count]
        for sanitised in [_sanitise_url_for_output(str(item))]
        if sanitised
    ]


def _sanitise_url_for_output(url: str) -> str:
    """Remove credentials, query values and fragments before model/backend exposure."""

    try:
        parsed = urlsplit(url)
        if parsed.scheme.lower() not in {"http", "https"}:
            return ""
        hostname = (parsed.hostname or "").lower()
        if not hostname:
            return ""
        if ":" in hostname and not hostname.startswith("["):
            hostname = f"[{hostname}]"
        netloc = hostname
        if parsed.port is not None:
            netloc = f"{netloc}:{parsed.port}"
        return urlunsplit((parsed.scheme.lower(), netloc, parsed.path or "/", "", ""))
    except (TypeError, ValueError):
        return ""
