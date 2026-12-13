"""Deterministic, side-effect-free QR payload classification.

The classifier only observes and parses the decoded string.  It never opens a
URL, executes an app action, connects to Wi-Fi, or makes a risk decision.
``raw_content`` is retained on the internal object for the request lifetime;
callers must use the redacted fields when constructing a public response.
"""

from dataclasses import dataclass
import re
from typing import Any, Dict, Optional
from urllib.parse import urlsplit

from app.contracts.models_v2 import ClassificationConfidence, PayloadType


@dataclass(frozen=True)
class QRPayloadInternal:
    """Backend observation passed between parsing and orchestration layers."""

    raw_content: str
    payload_type: PayloadType
    platform: Optional[str]
    scheme: Optional[str]
    classification_confidence: ClassificationConfidence
    details: Dict[str, Any]


_WIFI_PREFIX = re.compile(r"^WIFI:", re.IGNORECASE)
_VCARD_PREFIX = re.compile(r"^BEGIN:VCARD(?:\r?\n|$)", re.IGNORECASE)
_OPAQUE_TOKEN = re.compile(r"^[A-Z0-9_-]+(?:\|[A-Z0-9_-]+){2,}$", re.IGNORECASE)
_SUPPORTED_APP_SCHEMES = frozenset({"demoapp", "weixin"})


def _internal(
    raw: str,
    payload_type: PayloadType,
    *,
    platform: Optional[str],
    scheme: Optional[str],
    confidence: ClassificationConfidence,
    details: Dict[str, Any],
) -> QRPayloadInternal:
    return QRPayloadInternal(
        raw_content=raw,
        payload_type=payload_type,
        platform=platform,
        scheme=scheme,
        classification_confidence=confidence,
        details=details,
    )


def _parse_wifi(raw: str) -> Optional[QRPayloadInternal]:
    candidate = raw.strip()
    if not _WIFI_PREFIX.match(candidate):
        return None

    fields: Dict[str, str] = {}
    for part in candidate[5:].split(";"):
        if not part or ":" not in part:
            continue
        key, value = part.split(":", 1)
        fields[key.upper()] = value

    security = fields.get("T") or None
    ssid = fields.get("S", "")
    hidden_value = fields.get("H", "").strip().lower()
    return _internal(
        raw,
        PayloadType.WIFI,
        platform="generic",
        scheme="WIFI",
        confidence=ClassificationConfidence.HIGH,
        details={
            "ssid": ssid,
            "security": security,
            "hidden": hidden_value in {"1", "true", "yes"},
            "password_present": bool(fields.get("P")),
        },
    )


def _classify_uri(raw: str) -> Optional[QRPayloadInternal]:
    candidate = raw.strip()
    try:
        parsed = urlsplit(candidate)
    except ValueError:
        scheme = candidate.split(":", 1)[0].lower() if ":" in candidate else None
        if not scheme:
            return None
        return _internal(
            raw,
            PayloadType.UNKNOWN,
            platform="unknown",
            scheme=scheme,
            confidence=ClassificationConfidence.LOW,
            details={"reason": "malformed_uri"},
        )
    scheme = parsed.scheme.lower()
    if not scheme:
        return None

    if scheme == "wxp":
        return _internal(
            raw,
            PayloadType.PAYMENT,
            platform="wechat",
            scheme="wxp",
            confidence=ClassificationConfidence.HIGH,
            details={"provider": "wechat", "token_present": bool(parsed.path or parsed.netloc)},
        )

    if scheme == "weixin" and parsed.netloc.lower() == "wxpay":
        return _internal(
            raw,
            PayloadType.PAYMENT,
            platform="wechat",
            scheme="weixin",
            confidence=ClassificationConfidence.HIGH,
            details={"provider": "wechat", "token_present": bool(parsed.path)},
        )

    if scheme in {"http", "https"}:
        hostname = (parsed.hostname or "").lower() or None
        # A QR may contain text that merely starts with ``http://``.  Keep
        # malformed values as plain text instead of routing them to the URL
        # agent; URL validation remains a separate legacy concern.
        if hostname is None or any(char.isspace() for char in candidate):
            return None
        try:
            port = parsed.port
        except ValueError:
            return None
        if port is not None and not 1 <= port <= 65535:
            return None
        if hostname == "qr.alipay.com":
            return _internal(
                raw,
                PayloadType.PAYMENT,
                platform="alipay",
                scheme=scheme,
                confidence=ClassificationConfidence.HIGH,
                details={"provider": "alipay", "token_present": bool(parsed.path)},
            )
        if hostname == "u.wechat.com":
            return _internal(
                raw,
                PayloadType.WECHAT_CONTACT_CARD,
                platform="wechat",
                scheme=scheme,
                confidence=ClassificationConfidence.HIGH,
                details={"provider": "wechat", "contact_token_present": bool(parsed.path)},
            )
        return _internal(
            raw,
            PayloadType.WEB_URL,
            platform="generic",
            scheme=scheme,
            confidence=ClassificationConfidence.HIGH,
            details={
                "host": hostname,
                "path": parsed.path or "/",
                "query_present": bool(parsed.query),
            },
        )

    if scheme in _SUPPORTED_APP_SCHEMES:
        return _internal(
            raw,
            PayloadType.APP_DEEP_LINK,
            platform="wechat" if scheme == "weixin" else "demo",
            scheme=scheme,
            confidence=ClassificationConfidence.MEDIUM,
            details={
                "host": parsed.netloc or None,
                "path": parsed.path or "/",
                "query_present": bool(parsed.query),
            },
        )

    # An unrecognised URI scheme is deliberately not treated as an executable
    # app deep link.  It remains an opaque, successfully decoded payload.
    return _internal(
        raw,
        PayloadType.UNKNOWN,
        platform="unknown",
        scheme=scheme,
        confidence=ClassificationConfidence.LOW,
        details={"reason": "unsupported_uri_scheme"},
    )


def classify_payload(raw: str) -> QRPayloadInternal:
    """Classify a decoded QR string using stable, data-independent rules."""

    if not isinstance(raw, str):
        raise TypeError("raw payload must be a string")

    candidate = raw.strip()
    wifi = _parse_wifi(raw)
    if wifi is not None:
        return wifi

    uri_result = _classify_uri(candidate)
    if uri_result is not None:
        return uri_result

    if _VCARD_PREFIX.match(candidate) or _OPAQUE_TOKEN.fullmatch(candidate):
        return _internal(
            raw,
            PayloadType.UNKNOWN,
            platform="unknown",
            scheme=None,
            confidence=ClassificationConfidence.LOW,
            details={"reason": "unrecognised_payload"},
        )

    return _internal(
        raw,
        PayloadType.PLAIN_TEXT,
        platform="generic",
        scheme=None,
        confidence=ClassificationConfidence.MEDIUM,
        details={"length": len(candidate)},
    )
