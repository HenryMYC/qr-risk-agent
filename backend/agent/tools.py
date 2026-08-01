"""Allow-listed deterministic tools used by the bounded URL risk Agent."""

from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass
from enum import Enum
from typing import Optional, Protocol, Tuple
from urllib.parse import parse_qsl, urlsplit, urlunsplit

from .models import EvidenceItem


class InvalidAgentInput(ValueError):
    """Raised when the backend-to-Agent input contract is violated."""


@dataclass(frozen=True)
class URLContext:
    """Parsed URL data safe for deterministic tool inspection."""

    original_url: str
    scheme: str
    hostname: str
    port: Optional[int]
    path: str
    query: str
    has_userinfo: bool

    @property
    def sanitised_lookup_url(self) -> str:
        """Return the minimum URL data permitted for a reputation lookup."""

        hostname = self.hostname
        try:
            if ipaddress.ip_address(hostname).version == 6:
                hostname = "[" + hostname + "]"
        except ValueError:
            pass

        netloc = hostname
        if self.port is not None:
            netloc = "{0}:{1}".format(netloc, self.port)
        return urlunsplit((self.scheme, netloc, self.path, "", ""))

    @classmethod
    def from_url(cls, url: str) -> "URLContext":
        if not isinstance(url, str) or not url.strip():
            raise InvalidAgentInput("The Agent requires a non-empty URL string")
        if url != url.strip():
            raise InvalidAgentInput("The Agent requires a normalised URL")

        try:
            parsed = urlsplit(url)
            port = parsed.port
        except ValueError as exc:
            raise InvalidAgentInput("The URL could not be parsed") from exc

        scheme = parsed.scheme.lower()
        if scheme not in {"http", "https"}:
            raise InvalidAgentInput("Only http and https URLs are supported")
        if not parsed.hostname:
            raise InvalidAgentInput("The URL must contain a hostname")

        try:
            hostname = parsed.hostname.rstrip(".").encode("idna").decode("ascii").lower()
        except UnicodeError as exc:
            raise InvalidAgentInput("The URL hostname is invalid") from exc

        return cls(
            original_url=url,
            scheme=scheme,
            hostname=hostname,
            port=port,
            path=parsed.path or "/",
            query=parsed.query,
            has_userinfo=parsed.username is not None or parsed.password is not None,
        )


class ReputationVerdict(str, Enum):
    """Normalised verdict returned by an injected reputation provider."""

    BENIGN = "benign"
    MALICIOUS = "malicious"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class ReputationRecord:
    """Sanitised result returned by a reputation provider."""

    verdict: ReputationVerdict
    source: str


class ReputationProvider(Protocol):
    """Port for an optional local or approved reputation service."""

    def lookup(self, url: str) -> Optional[ReputationRecord]:
        """Return a normalised record, or ``None`` when no result exists."""


@dataclass(frozen=True)
class ToolObservation:
    """Typed output from an allow-listed Agent tool."""

    source: str
    status: str
    score_delta: int
    evidence: Tuple[EvidenceItem, ...]
    verdict: Optional[ReputationVerdict] = None


class URLFeatureTool:
    """Inspect URL structure without opening the destination."""

    name = "url_features"

    _SHORTENER_HOSTS = frozenset(
        {
            "bit.ly",
            "buff.ly",
            "cutt.ly",
            "is.gd",
            "rebrand.ly",
            "t.co",
            "tiny.cc",
            "tinyurl.com",
        }
    )
    _SENSITIVE_TERMS = frozenset(
        {
            "account",
            "auth",
            "bank",
            "confirm",
            "credential",
            "login",
            "password",
            "payment",
            "secure",
            "signin",
            "update",
            "verify",
            "wallet",
        }
    )
    _REDIRECT_PARAMETER_NAMES = frozenset(
        {"continue", "destination", "next", "redirect", "redirect_uri", "target", "url"}
    )

    def inspect(self, context: URLContext) -> ToolObservation:
        signals = []

        def add(code: str, severity: str, description: str, points: int) -> None:
            signals.append(
                (
                    points,
                    EvidenceItem(
                        source=self.name,
                        code=code,
                        severity=severity,
                        description=description,
                    ),
                )
            )

        if context.scheme == "http":
            add(
                "unencrypted_scheme",
                "medium",
                "The URL uses HTTP instead of HTTPS.",
                8,
            )

        try:
            ipaddress.ip_address(context.hostname)
        except ValueError:
            pass
        else:
            add(
                "ip_address_host",
                "high",
                "The destination uses an IP address instead of a domain name.",
                28,
            )

        if "xn--" in context.hostname:
            add(
                "punycode_hostname",
                "high",
                "The hostname contains an internationalised-domain encoding.",
                22,
            )

        if context.has_userinfo:
            add(
                "userinfo_in_url",
                "high",
                "The URL contains user information before the hostname.",
                25,
            )

        default_port = 443 if context.scheme == "https" else 80
        if context.port is not None and context.port != default_port:
            add(
                "nonstandard_port",
                "medium",
                "The URL uses a non-standard network port.",
                8,
            )

        if context.hostname in self._SHORTENER_HOSTS:
            add(
                "shortened_url",
                "medium",
                "The destination is hidden behind a URL-shortening service.",
                14,
            )

        hostname_labels = context.hostname.split(".")
        if len(hostname_labels) > 4:
            add(
                "many_subdomains",
                "medium",
                "The hostname contains an unusually deep subdomain chain.",
                10,
            )

        if context.hostname.count("-") >= 4:
            add(
                "many_hostname_hyphens",
                "medium",
                "The hostname contains an unusual number of hyphens.",
                8,
            )

        host_terms = set(context.hostname.replace("-", ".").split("."))
        path_terms = set(re.findall(r"[a-z0-9]+", context.path.lower()))
        if host_terms & self._SENSITIVE_TERMS:
            add(
                "sensitive_term_in_hostname",
                "high",
                "The hostname uses account, payment, or sign-in language.",
                20,
            )
        elif path_terms & self._SENSITIVE_TERMS:
            add(
                "sensitive_term_in_path",
                "medium",
                "The path uses account, payment, or sign-in language.",
                14,
            )

        if len(context.original_url) > 200:
            add(
                "long_url",
                "medium",
                "The URL is unusually long and may conceal its destination.",
                8,
            )

        # Query values remain untrusted data. Only parameter names and whether a
        # value structurally contains another URL are inspected.
        for name, value in parse_qsl(
            context.query,
            keep_blank_values=True,
            max_num_fields=50,
        ):
            if name.lower() in self._REDIRECT_PARAMETER_NAMES and value.lower().startswith(
                ("http://", "https://")
            ):
                add(
                    "nested_destination",
                    "medium",
                    "The URL includes another destination in a redirect parameter.",
                    8,
                )
                break

        ordered = tuple(
            item
            for _, item in sorted(
                signals,
                key=lambda pair: (-pair[0], pair[1].code),
            )
        )
        return ToolObservation(
            source=self.name,
            status="ok",
            score_delta=sum(points for points, _ in signals),
            evidence=ordered,
        )


class ReputationTool:
    """Adapt an approved provider to the Agent's typed tool contract."""

    name = "reputation"

    def __init__(self, provider: ReputationProvider) -> None:
        self._provider = provider

    def inspect(self, context: URLContext) -> ToolObservation:
        record = self._provider.lookup(context.sanitised_lookup_url)
        if record is None:
            return ToolObservation(
                source=self.name,
                status="unknown",
                score_delta=0,
                evidence=(
                    EvidenceItem(
                        source=self.name,
                        code="no_reputation_result",
                        severity="unknown",
                        description="The reputation source returned no result.",
                    ),
                ),
            )

        source_name = record.source.strip() or self.name
        if record.verdict is ReputationVerdict.MALICIOUS:
            return ToolObservation(
                source=self.name,
                status="ok",
                score_delta=80,
                verdict=record.verdict,
                evidence=(
                    EvidenceItem(
                        source=source_name,
                        code="confirmed_malicious",
                        severity="high",
                        description=(
                            "An approved reputation source identifies the URL as malicious."
                        ),
                    ),
                ),
            )
        if record.verdict is ReputationVerdict.BENIGN:
            return ToolObservation(
                source=self.name,
                status="ok",
                score_delta=-5,
                verdict=record.verdict,
                evidence=(
                    EvidenceItem(
                        source=source_name,
                        code="known_benign",
                        severity="info",
                        description="An approved reputation source identifies the URL as benign.",
                    ),
                ),
            )
        return ToolObservation(
            source=self.name,
            status="unknown",
            score_delta=0,
            verdict=record.verdict,
            evidence=(
                EvidenceItem(
                    source=source_name,
                    code="reputation_unknown",
                    severity="unknown",
                    description="The reputation source could not classify the URL.",
                ),
            ),
        )
