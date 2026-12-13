"""Iteration 2 multi-type Agent dispatcher and context comparison."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from time import perf_counter
from typing import Callable, Dict, Mapping, Optional, Sequence, Tuple
from urllib.parse import urlsplit

from .models import EvidenceItem, RiskLevel, validate_agent_output
from .models_v2 import (
    AgentResultV2,
    Assessment,
    ContextAssessment,
    ContextExtractionStatus,
    ContextStatus,
    ImageContext,
    ImageContextInput,
    PayloadType,
    QRPayload,
    QRPayloadInput,
    ToolRun,
    ToolRunStatus,
    coerce_image_context,
    coerce_qr_payload,
)
from .service import URLAnalysisTrace, analyze_url_with_trace
from .tools import ToolObservation


_WEB_TOOL_NAMES = (
    "inspect_url_structure",
    "lookup_url_reputation",
    "lookup_virustotal_url",
    "inspect_page_in_sandbox",
)

_NON_WEB_TOOL_NAMES = {
    PayloadType.PAYMENT: "inspect_payment_payload",
    PayloadType.WECHAT_CONTACT_CARD: "inspect_contact_payload",
    PayloadType.APP_DEEP_LINK: "inspect_app_deep_link",
    PayloadType.PLAIN_TEXT: "inspect_plain_text_payload",
    PayloadType.WIFI: "inspect_wifi_payload",
    PayloadType.UNKNOWN: "inspect_unknown_payload",
}

_PAYMENT_CONTEXT_MISMATCH_SCORE = 85
_OFFICIAL_CONTACT_MISMATCH_SCORE = 80
_SENSITIVE_APP_MISMATCH_SCORE = 60
_WIFI_CONTEXT_MISMATCH_SCORE = 60


@dataclass(frozen=True)
class _Claim:
    kind: str
    label: str
    normalised_text: str


URLTraceAnalyzer = Callable[[str], URLAnalysisTrace]


class MultiTypeAgent:
    """Route Backend-classified payloads without executing non-Web actions."""

    def __init__(
        self,
        url_trace_analyzer: URLTraceAnalyzer = analyze_url_with_trace,
    ) -> None:
        self._url_trace_analyzer = url_trace_analyzer

    def analyze_payload(
        self,
        payload: QRPayloadInput,
        image_context: ImageContextInput,
        analysis_id: str,
    ) -> dict:
        """Return the frozen AgentResultV2 dictionary for one classified payload."""

        resolved_payload = coerce_qr_payload(payload)
        resolved_context = coerce_image_context(image_context)
        if not isinstance(analysis_id, str) or not analysis_id.strip():
            raise ValueError("analysis_id must be a non-empty string")
        if len(analysis_id) > 128:
            raise ValueError("analysis_id is too long")

        if resolved_payload.payload_type is PayloadType.WEB_URL:
            result = self._analyze_web(resolved_payload, resolved_context)
        else:
            result = self._analyze_non_web(resolved_payload, resolved_context)
        return result.to_dict()

    def _analyze_web(
        self, payload: QRPayload, image_context: ImageContext
    ) -> AgentResultV2:
        normalized_url = payload.details.get("normalized_url")
        if not isinstance(normalized_url, str) or not _is_http_url(normalized_url):
            return self._invalid_web_result(payload, image_context)

        try:
            trace = self._url_trace_analyzer(normalized_url)
            validate_agent_output(trace.result)
            legacy_evidence = _evidence_from_legacy(trace.result["evidence"])
        except TimeoutError:
            return self._failed_web_result(
                payload,
                image_context,
                ToolRunStatus.TIMEOUT,
                "agent_timeout",
                "The URL analysis timed out, so the result is unknown.",
            )
        except Exception:
            return self._failed_web_result(
                payload,
                image_context,
                ToolRunStatus.UNAVAILABLE,
                "agent_unavailable",
                "The URL analysis was unavailable, so the result is unknown.",
            )

        context_result, context_evidence, context_run = _compare_context(
            payload,
            image_context,
            resolved_url=trace.result.get("final_url"),
        )
        evidence = legacy_evidence + context_evidence
        (
            risk_level,
            risk_score,
            binary_prediction,
            summary,
            recommendation,
        ) = _fuse_web_context_risk(
            RiskLevel(str(trace.result["risk_level"])),
            trace.result["risk_score"],
            trace.result["binary_prediction"],
            str(trace.result["summary"]),
            str(trace.result["recommendation"]),
            context_result,
            evidence,
        )

        assessment = Assessment(
            risk_level=risk_level,
            risk_score=risk_score,
            binary_prediction=binary_prediction,
            summary=summary,
            recommendation=recommendation,
            context_assessment=context_result,
            evidence=evidence,
        )
        tool_runs = _web_tool_runs(trace) + (context_run,)
        return AgentResultV2(assessment=assessment, tool_runs=tool_runs)

    def _invalid_web_result(
        self, payload: QRPayload, image_context: ImageContext
    ) -> AgentResultV2:
        evidence = (
            EvidenceItem(
                "qr_payload",
                "invalid_web_payload",
                "unknown",
                "The classified Web payload did not contain a valid normalized HTTP or HTTPS URL.",
            ),
        )
        context_result, context_evidence, context_run = _compare_context(
            payload, image_context
        )
        tool_runs = (
            ToolRun(
                "inspect_url_structure",
                ToolRunStatus.FAILED,
                0,
                1,
                "invalid_web_payload",
            ),
        ) + tuple(
            ToolRun(name, ToolRunStatus.SKIPPED, 0, 0, None)
            for name in _WEB_TOOL_NAMES[1:]
        )
        return AgentResultV2(
            assessment=Assessment(
                RiskLevel.UNKNOWN,
                50,
                None,
                "The Web payload could not be analysed because its normalized URL was invalid.",
                "Do not treat this result as safe. Verify the destination independently.",
                context_result,
                evidence + context_evidence,
            ),
            tool_runs=tool_runs + (context_run,),
        )

    def _failed_web_result(
        self,
        payload: QRPayload,
        image_context: ImageContext,
        status: ToolRunStatus,
        error_code: str,
        description: str,
    ) -> AgentResultV2:
        evidence = (EvidenceItem("agent", error_code, "unknown", description),)
        context_result, context_evidence, context_run = _compare_context(
            payload, image_context
        )
        first_run = ToolRun(
            "inspect_url_structure", status, 0, len(evidence), error_code
        )
        other_runs = tuple(
            ToolRun(name, ToolRunStatus.SKIPPED, 0, 0, None)
            for name in _WEB_TOOL_NAMES[1:]
        )
        combined_evidence = evidence + context_evidence
        (
            risk_level,
            risk_score,
            binary_prediction,
            summary,
            recommendation,
        ) = _fuse_web_context_risk(
            RiskLevel.UNKNOWN,
            50,
            None,
            description,
            "Do not treat this result as safe. Try again later or verify the destination independently.",
            context_result,
            combined_evidence,
        )
        return AgentResultV2(
            assessment=Assessment(
                risk_level,
                risk_score,
                binary_prediction,
                summary,
                recommendation,
                context_result,
                combined_evidence,
            ),
            tool_runs=(first_run,) + other_runs + (context_run,),
        )

    def _analyze_non_web(
        self, payload: QRPayload, image_context: ImageContext
    ) -> AgentResultV2:
        evidence, inspector_run, summary, recommendation = _inspect_non_web(payload)
        context_result, context_evidence, context_run = _compare_context(
            payload, image_context
        )
        combined_evidence = evidence + context_evidence
        (
            risk_level,
            risk_score,
            binary_prediction,
            summary,
            recommendation,
        ) = _fuse_non_web_context_risk(
            payload,
            context_result,
            combined_evidence,
            summary,
            recommendation,
        )
        web_runs = tuple(
            ToolRun(name, ToolRunStatus.SKIPPED, 0, 0, None)
            for name in _WEB_TOOL_NAMES
        )
        return AgentResultV2(
            assessment=Assessment(
                risk_level=risk_level,
                risk_score=risk_score,
                binary_prediction=binary_prediction,
                summary=summary,
                recommendation=recommendation,
                context_assessment=context_result,
                evidence=combined_evidence,
            ),
            tool_runs=web_runs + (inspector_run, context_run),
        )


def _inspect_non_web(
    payload: QRPayload,
) -> Tuple[Tuple[EvidenceItem, ...], ToolRun, str, str]:
    started = perf_counter()
    tool_name = _NON_WEB_TOOL_NAMES[payload.payload_type]
    evidence = []

    if payload.payload_type is PayloadType.PAYMENT:
        evidence.append(
            EvidenceItem(
                "qr_payload",
                "payment_action_detected",
                "medium",
                "The QR payload represents a payment action; the Agent did not execute it.",
            )
        )
        summary = "A payment QR payload was detected. It was inspected statically and was not executed."
        recommendation = "Verify the recipient and amount through an official channel before making any payment."
    elif payload.payload_type is PayloadType.WECHAT_CONTACT_CARD:
        evidence.append(
            EvidenceItem(
                "qr_payload",
                "personal_contact_action",
                "medium",
                "The QR payload represents a personal contact action; the Agent did not add the contact.",
            )
        )
        summary = "A WeChat contact action was detected. It was not opened or executed."
        recommendation = "Verify the person's identity through a separate official channel before adding the contact."
    elif payload.payload_type is PayloadType.APP_DEEP_LINK:
        action_hint = " ".join(
            str(payload.details.get(name) or "")
            for name in ("action_hint", "host", "path")
        ).lower()
        sensitive = bool(
            re.search(r"(?:transfer|payment|pay|wallet|login|verify)", action_hint)
        )
        evidence.append(
            EvidenceItem(
                "qr_payload",
                "sensitive_app_action_hint" if sensitive else "app_deep_link_detected",
                "medium" if sensitive else "low",
                (
                    "The app link contains a potentially sensitive static action hint and was not opened."
                    if sensitive
                    else "A custom app deep link was detected and was not opened."
                ),
            )
        )
        summary = "An application deep link was detected. It was inspected statically and was not launched."
        recommendation = "Open the relevant app yourself only if you expected this action and trust its source."
    elif payload.payload_type is PayloadType.PLAIN_TEXT:
        evidence.append(
            EvidenceItem(
                "qr_payload",
                "plain_text_payload",
                "info",
                "The QR payload contains plain text and does not directly launch an external action.",
            )
        )
        lowered = payload.raw_content.casefold()
        if re.search(r"(?:urgent|immediately|locked|verify now)", lowered):
            evidence.append(
                EvidenceItem(
                    "qr_payload",
                    "urgency_language",
                    "medium",
                    "The decoded text uses urgency or account-pressure language; this is a caution signal, not proof of maliciousness.",
                )
            )
        if re.search(r"(?:pay|payment|transfer|付款|支付)", lowered):
            evidence.append(
                EvidenceItem(
                    "qr_payload",
                    "payment_language",
                    "medium",
                    "The decoded text mentions a payment-related action; this is a caution signal, not proof of maliciousness.",
                )
            )
        summary = "A plain-text QR payload was detected and inspected without executing any action."
        recommendation = "Read the displayed text critically and verify any requested action through an official channel."
    elif payload.payload_type is PayloadType.WIFI:
        security = str(payload.details.get("security") or "").strip().lower()
        is_open = security in {"", "none", "nopass", "open"}
        evidence.append(
            EvidenceItem(
                "qr_payload",
                "open_wifi_network" if is_open else "wifi_configuration_detected",
                "medium" if is_open else "info",
                (
                    "The QR configures an open Wi-Fi network; the Agent did not connect to it."
                    if is_open
                    else "The QR contains Wi-Fi configuration data; the Agent did not connect to the network."
                ),
            )
        )
        summary = "A Wi-Fi configuration QR payload was detected. The Agent did not connect to the network."
        recommendation = "Confirm the network name and owner before connecting, especially on an open network."
    else:
        evidence.append(
            EvidenceItem(
                "qr_payload",
                "opaque_payload",
                "unknown",
                "The decoded payload uses an unsupported or opaque structure, so its action cannot be interpreted safely.",
            )
        )
        summary = "The QR payload was decoded, but its action could not be interpreted safely."
        recommendation = "Do not execute or copy this payload into another application unless an official source verifies it."

    duration_ms = max(0, round((perf_counter() - started) * 1000))
    run = ToolRun(
        tool_name,
        ToolRunStatus.SUCCESS,
        duration_ms,
        len(evidence),
        None,
    )
    return tuple(evidence), run, summary, recommendation


def _compare_context(
    payload: QRPayload,
    image_context: ImageContext,
    resolved_url: Optional[str] = None,
) -> Tuple[ContextAssessment, Tuple[EvidenceItem, ...], ToolRun]:
    started = perf_counter()
    decoded_action = _decoded_action(payload, resolved_url)
    if (
        image_context.extraction_status is not ContextExtractionStatus.SUCCESS
        or not image_context.ocr_text.strip()
    ):
        assessment = ContextAssessment(
            ContextStatus.NOT_ASSESSED,
            None,
            decoded_action,
            None,
        )
        run = ToolRun(
            "compare_image_context",
            ToolRunStatus.SKIPPED,
            max(0, round((perf_counter() - started) * 1000)),
            0,
            None,
        )
        return assessment, (), run

    claim = _infer_claim(image_context.ocr_text)
    if claim is None:
        assessment = ContextAssessment(
            ContextStatus.NOT_ASSESSED,
            None,
            decoded_action,
            "The extracted text did not express a sufficiently clear action to compare.",
        )
        run = ToolRun(
            "compare_image_context",
            ToolRunStatus.SUCCESS,
            max(0, round((perf_counter() - started) * 1000)),
            0,
            None,
        )
        return assessment, (), run

    matches = _claim_matches_payload(claim, payload, resolved_url)
    if matches is None:
        assessment = ContextAssessment(
            ContextStatus.NOT_ASSESSED,
            claim.label,
            decoded_action,
            "The extracted claim was meaningful, but the available payload facts were insufficient for a reliable comparison.",
        )
        run = ToolRun(
            "compare_image_context",
            ToolRunStatus.SUCCESS,
            max(0, round((perf_counter() - started) * 1000)),
            0,
            None,
        )
        return assessment, (), run

    if matches:
        status = ContextStatus.MATCH
        reason = (
            f"The image claims {claim.label}, which is consistent with the decoded action to {decoded_action}."
        )
        evidence = (
            EvidenceItem(
                "image_context",
                "context_payload_match",
                "info",
                reason,
            ),
        )
    else:
        status = ContextStatus.MISMATCH
        brand_mismatch, credential_request, host = _web_context_signals(
            claim, payload, resolved_url
        )
        if brand_mismatch:
            reason = (
                "The image presents a Monash-branded service, but the decoded QR "
                f"would open {host or 'a non-Monash destination'}, which is not an "
                "official Monash domain."
            )
        else:
            reason = (
                f"The image claims {claim.label}, but the decoded QR action would {decoded_action}."
            )
        mismatch_severity = (
            "medium" if payload.payload_type is PayloadType.WEB_URL else "high"
        )
        evidence_items = [
            EvidenceItem(
                "image_context",
                "context_payload_mismatch",
                mismatch_severity,
                reason,
            )
        ]
        if brand_mismatch:
            evidence_items.append(
                EvidenceItem(
                    "image_context",
                    "brand_domain_mismatch",
                    "high",
                    "The image uses Monash branding, but the decoded hostname is not an official Monash domain.",
                )
            )
        if credential_request:
            evidence_items.append(
                EvidenceItem(
                    "image_context",
                    "credential_request",
                    "high",
                    "The image or decoded Web path asks for account verification, sign-in, or credentials.",
                )
            )
        if (
            payload.payload_type is PayloadType.WECHAT_CONTACT_CARD
            and claim.kind == "official_support"
        ):
            evidence_items.append(
                EvidenceItem(
                    "image_context",
                    "official_support_to_personal_contact",
                    "high",
                    "The image presents an official support service, but the QR opens a personal WeChat contact action.",
                )
            )
        if (
            payload.payload_type is PayloadType.WIFI
            and claim.kind == "wifi"
            and "monash" in claim.normalised_text
        ):
            evidence_items.append(
                EvidenceItem(
                    "image_context",
                    "ssid_context_mismatch",
                    "medium",
                    "The advertised Monash Wi-Fi identity does not match the decoded network name.",
                )
            )
        evidence = tuple(evidence_items)
    assessment = ContextAssessment(status, claim.label, decoded_action, reason)
    run = ToolRun(
        "compare_image_context",
        ToolRunStatus.SUCCESS,
        max(0, round((perf_counter() - started) * 1000)),
        len(evidence),
        None,
    )
    return assessment, evidence, run


def _infer_claim(text: str) -> Optional[_Claim]:
    normalised = unicodedata.normalize("NFKC", text).casefold()
    normalised = " ".join(normalised.split())[:600]
    if not normalised or "neutral background" in normalised:
        return None
    if re.search(
        r"(?:room information|room details|exam room|final exam information|order number)",
        normalised,
    ):
        return _Claim("text", "display information contained in the QR", normalised)
    if re.search(r"(?:wi[ -]?fi|wireless network|scan to connect)", normalised):
        return _Claim("wifi", "connect to the advertised Wi-Fi network", normalised)
    if re.search(r"(?:open (?:this item )?in .*app|open in wechat|launch .*app)", normalised):
        return _Claim("app", "open content in an application", normalised)
    if re.search(r"(?:it support|helpdesk|urgent help|refund support|contact service)", normalised):
        return _Claim("official_support", "contact an official support service", normalised)
    if re.search(r"(?:add contact|add wechat|study group|personal contact)", normalised):
        return _Claim("contact", "add or contact a person", normalised)
    if re.search(r"(?:\bpay\b|payment|pay with|pay here|付款|支付)", normalised):
        return _Claim("payment", "make a payment", normalised)
    if re.search(
        r"(?:website|\bvisit\b|portal|information|enrolment|library|campus map|student service|event registration|workshop|free gift)",
        normalised,
    ):
        return _Claim("web", "visit a website or view online information", normalised)
    if re.search(r"(?:contact details|contact)", normalised):
        return _Claim("contact", "view or use contact details", normalised)
    return None


def _claim_matches_payload(
    claim: _Claim, payload: QRPayload, resolved_url: Optional[str]
) -> Optional[bool]:
    payload_type = payload.payload_type
    if payload_type is PayloadType.WEB_URL:
        if claim.kind != "web":
            return False
        brand_mismatch, _, final_host = _web_context_signals(
            claim, payload, resolved_url
        )
        input_host = _hostname(payload.details.get("normalized_url"))
        if brand_mismatch:
            return False
        if "official" in claim.normalised_text and (
            _is_test_host(final_host)
            or (input_host and final_host and input_host != final_host)
        ):
            return False
        return True
    if payload_type is PayloadType.PAYMENT:
        return claim.kind == "payment"
    if payload_type is PayloadType.WECHAT_CONTACT_CARD:
        if claim.kind == "official_support":
            return False
        return claim.kind == "contact"
    if payload_type is PayloadType.APP_DEEP_LINK:
        return claim.kind == "app"
    if payload_type is PayloadType.WIFI:
        if claim.kind != "wifi":
            return False
        ssid = str(payload.details.get("ssid") or "").casefold()
        if "monash" in claim.normalised_text and "monash" not in ssid:
            return False
        return True
    if payload_type is PayloadType.PLAIN_TEXT:
        if claim.kind != "text":
            return None
        raw = payload.raw_content.casefold()
        if "order number" in claim.normalised_text:
            return "order" in raw
        return any(token in raw for token in ("room", "workshop", "exam"))
    structure_hint = str(payload.details.get("structure_hint") or "").casefold()
    if "vcard" in structure_hint or payload.raw_content.lstrip().upper().startswith(
        "BEGIN:VCARD"
    ):
        return None
    if claim.kind in {"payment", "web", "official_support"}:
        return False
    return None


def _web_context_signals(
    claim: _Claim, payload: QRPayload, resolved_url: Optional[str]
) -> Tuple[bool, bool, Optional[str]]:
    """Return bounded Web-only identity and credential-lure observations."""

    if payload.payload_type is not PayloadType.WEB_URL:
        return False, False, None
    input_url = payload.details.get("normalized_url")
    input_host = _hostname(input_url)
    final_host = _hostname(resolved_url) or input_host
    brand_mismatch = (
        "monash" in claim.normalised_text and not _is_monash_host(final_host)
    )
    credential_text = bool(
        re.search(
            r"(?:verify (?:your )?account|account verification|credentials?|password|log[ -]?in|sign[ -]?in)",
            claim.normalised_text,
        )
    )
    url_text = " ".join(
        str(value or "") for value in (input_url, resolved_url)
    ).casefold()
    credential_url = bool(
        re.search(
            r"(?:^|[/._?=&-])(?:account|auth|login|password|signin|verify)(?:$|[/._?=&-])",
            url_text,
        )
    )
    return brand_mismatch, credential_text or credential_url, final_host


def _fuse_web_context_risk(
    risk_level: RiskLevel,
    risk_score: int,
    binary_prediction: Optional[int],
    summary: str,
    recommendation: str,
    context_assessment: ContextAssessment,
    evidence: Sequence[EvidenceItem],
) -> Tuple[RiskLevel, int, Optional[int], str, str]:
    """Apply deterministic OCR/URL guardrails after the legacy URL decision."""

    if context_assessment.status is not ContextStatus.MISMATCH:
        return (
            risk_level,
            risk_score,
            binary_prediction,
            summary,
            recommendation,
        )

    evidence_codes = {item.code for item in evidence}
    reason = context_assessment.reason or (
        "The surrounding image claim does not match the decoded Web destination."
    )
    if {"brand_domain_mismatch", "credential_request"}.issubset(evidence_codes):
        return (
            RiskLevel.HIGH,
            max(risk_score, 85),
            1,
            (
                "This destination is high risk. "
                + reason
                + " The brand/domain mismatch combined with an account verification "
                "or login request is a strong phishing indicator, even if live "
                "reputation or sandbox checks are unavailable."
            ),
            (
                "Do not open the destination or enter credentials. Use the "
                "organisation's official website or contact channel instead."
            ),
        )

    if risk_level is RiskLevel.HIGH:
        return (
            risk_level,
            max(risk_score, 70),
            1,
            summary.rstrip() + " " + reason,
            "Do not rely on the surrounding image claim. " + recommendation,
        )

    return (
        RiskLevel.MEDIUM,
        max(55, min(risk_score, 69)),
        None,
        (
            "This destination is medium risk because the surrounding image claim "
            "does not match the decoded Web destination. "
            + reason
        ),
        (
            "Do not continue until you verify the destination through an independent "
            "official channel."
        ),
    )


def _fuse_non_web_context_risk(
    payload: QRPayload,
    context_assessment: ContextAssessment,
    evidence: Sequence[EvidenceItem],
    summary: str,
    recommendation: str,
) -> Tuple[RiskLevel, Optional[int], Optional[int], str, str]:
    """Apply the calibrated Iteration 2 policy to selected non-Web mismatches."""

    if context_assessment.status is not ContextStatus.MISMATCH:
        return RiskLevel.UNKNOWN, None, None, summary, recommendation

    evidence_codes = {item.code for item in evidence}
    reason = context_assessment.reason or (
        "The surrounding image claim does not match the decoded QR action."
    )
    if payload.payload_type is PayloadType.PAYMENT:
        return (
            RiskLevel.HIGH,
            _PAYMENT_CONTEXT_MISMATCH_SCORE,
            None,
            (
                "This QR code is high risk because the surrounding image claim does "
                "not disclose that the decoded action initiates a payment. "
                + reason
            ),
            (
                "Do not proceed with the payment. Verify the intended service, "
                "recipient, and amount through an independent official channel."
            ),
        )

    if (
        payload.payload_type is PayloadType.WECHAT_CONTACT_CARD
        and "official_support_to_personal_contact" in evidence_codes
    ):
        return (
            RiskLevel.HIGH,
            _OFFICIAL_CONTACT_MISMATCH_SCORE,
            None,
            (
                "This QR code is high risk because an apparent official support claim "
                "leads to a personal WeChat contact action. "
                + reason
            ),
            (
                "Do not add or contact this account. Find the organisation's support "
                "details through its official website or another trusted channel."
            ),
        )

    if (
        payload.payload_type is PayloadType.APP_DEEP_LINK
        and "sensitive_app_action_hint" in evidence_codes
    ):
        return (
            RiskLevel.MEDIUM,
            _SENSITIVE_APP_MISMATCH_SCORE,
            None,
            (
                "This QR code is medium risk because the image claim does not disclose "
                "the sensitive action indicated by the application deep link. "
                + reason
            ),
            (
                "Do not launch the app action unless you expected it and have verified "
                "the QR source independently."
            ),
        )

    if payload.payload_type is PayloadType.WIFI:
        return (
            RiskLevel.MEDIUM,
            _WIFI_CONTEXT_MISMATCH_SCORE,
            None,
            (
                "This QR code is medium risk because the advertised network identity "
                "or purpose does not match the decoded Wi-Fi configuration. "
                + reason
            ),
            (
                "Do not connect automatically. Confirm the network name and owner "
                "through an independent official channel."
            ),
        )

    return (
        RiskLevel.UNKNOWN,
        None,
        None,
        summary + " The image claim does not match the decoded QR action.",
        "Do not rely on the surrounding image claim. " + recommendation,
    )


def _decoded_action(payload: QRPayload, resolved_url: Optional[str] = None) -> str:
    if payload.payload_type is PayloadType.WEB_URL:
        host = _hostname(resolved_url) or _hostname(
            payload.details.get("normalized_url")
        )
        return f"open the web destination {host}" if host else "open a web destination"
    if payload.payload_type is PayloadType.PAYMENT:
        platform = payload.platform or "configured"
        return f"start a {platform} payment action"
    if payload.payload_type is PayloadType.WECHAT_CONTACT_CARD:
        return "open a personal WeChat contact action"
    if payload.payload_type is PayloadType.APP_DEEP_LINK:
        platform = payload.platform or "external"
        return f"open a {platform} application deep link"
    if payload.payload_type is PayloadType.PLAIN_TEXT:
        return "display plain text"
    if payload.payload_type is PayloadType.WIFI:
        ssid = str(payload.details.get("ssid") or "unspecified")
        safe_ssid = " ".join(ssid.split())[:80]
        return f"configure the Wi-Fi network {safe_ssid}"
    return "process an unsupported or opaque action"


def _web_tool_runs(trace: URLAnalysisTrace) -> Tuple[ToolRun, ...]:
    by_name: Dict[str, ToolObservation] = {
        observation.source: observation for observation in trace.observations
    }
    runs = []
    for name in _WEB_TOOL_NAMES:
        observation = by_name.pop(name, None)
        if observation is not None:
            runs.append(_tool_run_from_observation(observation))
        elif name in trace.available_tools:
            runs.append(ToolRun(name, ToolRunStatus.SKIPPED, 0, 0, None))
        else:
            runs.append(
                ToolRun(
                    name,
                    ToolRunStatus.UNAVAILABLE,
                    0,
                    0,
                    "tool_not_configured",
                )
            )
    for observation in trace.observations:
        if observation.source in by_name:
            runs.append(_tool_run_from_observation(observation))
            by_name.pop(observation.source, None)
    return tuple(runs)


def _tool_run_from_observation(observation: ToolObservation) -> ToolRun:
    raw_status = observation.status.lower()
    if raw_status in {"ok", "unknown", "success"}:
        status = ToolRunStatus.SUCCESS
        error_code = None
    elif raw_status == "timeout":
        status = ToolRunStatus.TIMEOUT
        error_code = _observation_error_code(observation, "tool_timeout")
    elif raw_status == "skipped":
        status = ToolRunStatus.SKIPPED
        error_code = None
    elif raw_status == "unavailable":
        status = ToolRunStatus.UNAVAILABLE
        error_code = _observation_error_code(observation, "tool_unavailable")
    elif raw_status == "error" and any(
        item.code in {"tool_unavailable", "deepseek_unavailable"}
        for item in observation.evidence
    ):
        status = ToolRunStatus.UNAVAILABLE
        error_code = _observation_error_code(observation, "tool_unavailable")
    else:
        status = ToolRunStatus.FAILED
        error_code = _observation_error_code(observation, "tool_failed")
    return ToolRun(
        observation.source,
        status,
        observation.duration_ms,
        len(observation.evidence),
        error_code,
    )


def _observation_error_code(
    observation: ToolObservation, default: str
) -> str:
    for item in observation.evidence:
        if item.code:
            return item.code
    return default


def _evidence_from_legacy(values: Sequence[Mapping[str, str]]) -> Tuple[EvidenceItem, ...]:
    return tuple(
        EvidenceItem(
            source=item["source"],
            code=item["code"],
            severity=item["severity"],
            description=item["description"],
        )
        for item in values
    )


def _hostname(value: object) -> Optional[str]:
    if not isinstance(value, str):
        return None
    try:
        return (urlsplit(value).hostname or "").rstrip(".").casefold() or None
    except ValueError:
        return None


def _is_http_url(value: str) -> bool:
    try:
        parsed = urlsplit(value)
    except ValueError:
        return False
    return parsed.scheme.lower() in {"http", "https"} and bool(parsed.hostname)


def _is_monash_host(hostname: Optional[str]) -> bool:
    return bool(hostname and (hostname == "monash.edu" or hostname.endswith(".monash.edu")))


def _is_test_host(hostname: Optional[str]) -> bool:
    return bool(hostname and (hostname.endswith(".example.test") or hostname == "example.test"))


_DEFAULT_MULTITYPE_AGENT = MultiTypeAgent()


def analyze_payload(
    payload: QRPayloadInput,
    image_context: ImageContextInput,
    analysis_id: str,
) -> dict:
    """Stable Iteration 2 Agent callable used by the Backend adapter."""

    return _DEFAULT_MULTITYPE_AGENT.analyze_payload(
        payload, image_context, analysis_id
    )
