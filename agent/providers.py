"""Concrete HTTP providers for reputation and isolated page inspection."""

from __future__ import annotations

import base64
import re
from typing import Any, Iterator, Mapping, Optional, Tuple
from urllib.parse import urlsplit, urlunsplit

from .models import EvidenceItem
from .tools import (
    ReputationRecord,
    ReputationVerdict,
    SandboxRecord,
    VirusTotalURLRecord,
)


_MAX_SAFE_BROWSING_RESPONSE_BYTES = 256_000
_SAFE_BROWSING_THREAT_TYPES = {
    0: "THREAT_TYPE_UNSPECIFIED",
    1: "MALWARE",
    2: "SOCIAL_ENGINEERING",
    3: "UNWANTED_SOFTWARE",
    4: "POTENTIALLY_HARMFUL_APPLICATION",
}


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
        content_type = _response_content_type(response)
        if "protobuf" in content_type:
            threat_count, threat_types = _decode_safe_browsing_protobuf(
                _response_bytes(response)
            )
        else:
            threat_count, threat_types = _decode_safe_browsing_json(response.json())
        verdict = (
            ReputationVerdict.MALICIOUS
            if threat_count
            else ReputationVerdict.UNKNOWN
        )
        return ReputationRecord(
            verdict,
            "google-safe-browsing-v5",
            tuple(threat_types[:20]),
        )


class VirusTotalURLProvider:
    """Read existing VirusTotal URL reports without submitting URLs for analysis."""

    endpoint = "https://www.virustotal.com/api/v3/urls"

    def __init__(
        self,
        api_key: str,
        *,
        timeout_seconds: float = 10.0,
        client: Optional[Any] = None,
    ) -> None:
        if not api_key.strip():
            raise ValueError("VirusTotal API key is required")
        self._api_key = api_key
        self._client = client or _new_http_client(timeout_seconds)

    def lookup(self, url: str) -> Optional[VirusTotalURLRecord]:
        url_id = base64.urlsafe_b64encode(url.encode("utf-8")).decode("ascii")
        url_id = url_id.rstrip("=")
        response = self._client.get(
            f"{self.endpoint}/{url_id}",
            headers={"x-apikey": self._api_key},
        )
        if getattr(response, "status_code", None) == 404:
            return None
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, Mapping):
            raise ValueError("VirusTotal returned an invalid response")
        data = payload.get("data")
        if not isinstance(data, Mapping):
            raise ValueError("VirusTotal response is missing URL data")
        attributes = data.get("attributes")
        if not isinstance(attributes, Mapping):
            raise ValueError("VirusTotal response is missing URL attributes")
        raw_stats = attributes.get("last_analysis_stats")
        stats = raw_stats if isinstance(raw_stats, Mapping) else {}
        return VirusTotalURLRecord(
            harmless=_bounded_nonnegative_int(stats.get("harmless"), 1000),
            malicious=_bounded_nonnegative_int(stats.get("malicious"), 1000),
            suspicious=_bounded_nonnegative_int(stats.get("suspicious"), 1000),
            undetected=_bounded_nonnegative_int(stats.get("undetected"), 1000),
            reputation=_bounded_int(
                attributes.get("reputation"), -1_000_000, 1_000_000
            ),
            last_analysis_date=_optional_int(
                attributes.get("last_analysis_date"), 1, 4_102_444_800
            ),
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


def _response_content_type(response: Any) -> str:
    headers = getattr(response, "headers", None)
    if headers is None or not hasattr(headers, "get"):
        return ""
    value = headers.get("content-type", "") or headers.get("Content-Type", "")
    return _clean_text(value, 200).lower()


def _response_bytes(response: Any) -> bytes:
    content = getattr(response, "content", None)
    if not isinstance(content, bytes):
        raise ValueError("Safe Browsing returned a non-binary protobuf response")
    if len(content) > _MAX_SAFE_BROWSING_RESPONSE_BYTES:
        raise ValueError("Safe Browsing response exceeded the configured limit")
    return content


def _decode_safe_browsing_json(payload: Any) -> Tuple[int, list[str]]:
    if not isinstance(payload, Mapping):
        raise ValueError("Safe Browsing returned an invalid JSON response")
    raw_threats = payload.get("threats") or []
    threats = (
        [item for item in raw_threats if isinstance(item, Mapping)]
        if isinstance(raw_threats, list)
        else []
    )
    threat_types = sorted(
        {
            cleaned
            for item in threats
            for threat_type in (
                item.get("threatTypes")
                if isinstance(item.get("threatTypes"), list)
                else []
            )
            for cleaned in [_clean_text(threat_type, 100)]
            if cleaned
        }
    )
    return len(threats), threat_types


def _decode_safe_browsing_protobuf(payload: bytes) -> Tuple[int, list[str]]:
    """Decode the bounded SearchUrlsResponse fields used by this provider.

    Safe Browsing v5 direct HTTP responses use the protobuf wire format. The
    response contains repeated ThreatUrl messages in field 1 and a cache duration
    in field 2. Only the threat messages are needed for the Agent verdict.
    """

    threat_count = 0
    threat_type_values = set()
    for field_number, wire_type, value in _iter_protobuf_fields(payload):
        if field_number != 1 or wire_type != 2 or not isinstance(value, bytes):
            continue
        threat_count += 1
        if threat_count > 1000:
            raise ValueError("Safe Browsing returned too many threat entries")
        threat_type_values.update(_decode_threat_url_types(value))
    threat_types = sorted(
        _SAFE_BROWSING_THREAT_TYPES.get(value, f"THREAT_TYPE_{value}")
        for value in threat_type_values
    )
    return threat_count, threat_types


def _decode_threat_url_types(payload: bytes) -> set[int]:
    values = set()
    for field_number, wire_type, value in _iter_protobuf_fields(payload):
        if field_number != 2:
            continue
        if wire_type == 0 and isinstance(value, int):
            values.add(value)
        elif wire_type == 2 and isinstance(value, bytes):
            offset = 0
            while offset < len(value):
                item, offset = _read_protobuf_varint(value, offset)
                values.add(item)
    return values


def _iter_protobuf_fields(
    payload: bytes,
) -> Iterator[Tuple[int, int, object]]:
    offset = 0
    while offset < len(payload):
        key, offset = _read_protobuf_varint(payload, offset)
        field_number = key >> 3
        wire_type = key & 0x07
        if field_number < 1:
            raise ValueError("Safe Browsing returned an invalid protobuf field")
        if wire_type == 0:
            value, offset = _read_protobuf_varint(payload, offset)
        elif wire_type == 1:
            end = offset + 8
            if end > len(payload):
                raise ValueError("Safe Browsing protobuf was truncated")
            value, offset = payload[offset:end], end
        elif wire_type == 2:
            length, offset = _read_protobuf_varint(payload, offset)
            end = offset + length
            if end > len(payload):
                raise ValueError("Safe Browsing protobuf was truncated")
            value, offset = payload[offset:end], end
        elif wire_type == 5:
            end = offset + 4
            if end > len(payload):
                raise ValueError("Safe Browsing protobuf was truncated")
            value, offset = payload[offset:end], end
        else:
            raise ValueError("Safe Browsing protobuf used an unsupported wire type")
        yield field_number, wire_type, value


def _read_protobuf_varint(payload: bytes, offset: int) -> Tuple[int, int]:
    value = 0
    for shift in range(0, 70, 7):
        if offset >= len(payload):
            raise ValueError("Safe Browsing protobuf was truncated")
        byte = payload[offset]
        offset += 1
        value |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return value, offset
    raise ValueError("Safe Browsing protobuf contained an oversized varint")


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


def _bounded_int(value: Any, minimum: int, maximum: int) -> int:
    if isinstance(value, bool):
        return 0
    try:
        number = int(value)
    except (TypeError, ValueError, OverflowError):
        return 0
    return max(minimum, min(maximum, number))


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
