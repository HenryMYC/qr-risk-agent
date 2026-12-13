"""Frozen Iteration 2 Agent-side contracts for multi-type QR analysis."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, Mapping, Optional, Tuple, Union

from .models import ALLOWED_EVIDENCE_SEVERITIES, EvidenceItem, RiskLevel


class PayloadType(str, Enum):
    WEB_URL = "web_url"
    PAYMENT = "payment"
    WECHAT_CONTACT_CARD = "wechat_contact_card"
    APP_DEEP_LINK = "app_deep_link"
    PLAIN_TEXT = "plain_text"
    WIFI = "wifi"
    UNKNOWN = "unknown"


class ClassificationConfidence(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ContextExtractionStatus(str, Enum):
    SUCCESS = "success"
    EMPTY = "empty"
    UNAVAILABLE = "unavailable"


class ContextSource(str, Enum):
    OCR = "ocr"
    MOCK = "mock"
    NONE = "none"


class ContextStatus(str, Enum):
    MATCH = "match"
    MISMATCH = "mismatch"
    NOT_ASSESSED = "not_assessed"


class ToolRunStatus(str, Enum):
    SUCCESS = "success"
    TIMEOUT = "timeout"
    FAILED = "failed"
    SKIPPED = "skipped"
    UNAVAILABLE = "unavailable"


class AgentV2ValidationError(ValueError):
    """Raised when an Iteration 2 Agent input or result violates the contract."""


def _enum_value(enum_type: Any, value: Any, field_name: str) -> Any:
    try:
        return value if isinstance(value, enum_type) else enum_type(value)
    except (TypeError, ValueError) as exc:
        allowed = ", ".join(item.value for item in enum_type)
        raise AgentV2ValidationError(
            f"{field_name} must be one of: {allowed}"
        ) from exc


def _optional_text(value: Any, field_name: str) -> Optional[str]:
    if value is None:
        return None
    if not isinstance(value, str):
        raise AgentV2ValidationError(f"{field_name} must be a string or null")
    cleaned = value.strip()
    return cleaned or None


def _require_exact_details(
    details: Mapping[str, Any], required: Tuple[str, ...], payload_type: PayloadType
) -> None:
    if set(details) != set(required):
        raise AgentV2ValidationError(
            f"{payload_type.value} details must contain exactly: "
            + ", ".join(sorted(required))
        )


def _require_nullable_text(value: Any, field_name: str) -> None:
    if value is not None and not isinstance(value, str):
        raise AgentV2ValidationError(f"{field_name} must be a string or null")


def _validate_details(payload_type: PayloadType, details: Mapping[str, Any]) -> None:
    if payload_type is PayloadType.WEB_URL:
        _require_exact_details(
            details, ("normalized_url", "final_url"), payload_type
        )
        if not isinstance(details["normalized_url"], str):
            raise AgentV2ValidationError(
                "web_url details.normalized_url must be a string"
            )
        _require_nullable_text(details["final_url"], "web_url details.final_url")
        return

    if payload_type is PayloadType.PAYMENT:
        _require_exact_details(details, ("action", "payment_kind"), payload_type)
        if details["action"] != "payment":
            raise AgentV2ValidationError(
                'payment details.action must be "payment"'
            )
        _require_nullable_text(
            details["payment_kind"], "payment details.payment_kind"
        )
        return

    if payload_type is PayloadType.WECHAT_CONTACT_CARD:
        _require_exact_details(details, ("action",), payload_type)
        if details["action"] != "add_contact":
            raise AgentV2ValidationError(
                'wechat_contact_card details.action must be "add_contact"'
            )
        return

    if payload_type is PayloadType.APP_DEEP_LINK:
        _require_exact_details(
            details, ("host", "path", "action_hint"), payload_type
        )
        for field_name in ("host", "path", "action_hint"):
            _require_nullable_text(
                details[field_name], f"app_deep_link details.{field_name}"
            )
        return

    if payload_type is PayloadType.PLAIN_TEXT:
        _require_exact_details(details, ("text_length",), payload_type)
        text_length = details["text_length"]
        if isinstance(text_length, bool) or not isinstance(text_length, int):
            raise AgentV2ValidationError(
                "plain_text details.text_length must be a non-negative integer"
            )
        if text_length < 0:
            raise AgentV2ValidationError(
                "plain_text details.text_length must be a non-negative integer"
            )
        return

    if payload_type is PayloadType.WIFI:
        _require_exact_details(
            details,
            ("ssid", "security", "hidden", "password_present"),
            payload_type,
        )
        _require_nullable_text(details["ssid"], "wifi details.ssid")
        _require_nullable_text(details["security"], "wifi details.security")
        if details["hidden"] is not None and not isinstance(details["hidden"], bool):
            raise AgentV2ValidationError("wifi details.hidden must be boolean or null")
        if not isinstance(details["password_present"], bool):
            raise AgentV2ValidationError(
                "wifi details.password_present must be boolean"
            )
        return

    _require_exact_details(details, ("length", "structure_hint"), payload_type)
    length = details["length"]
    if isinstance(length, bool) or not isinstance(length, int) or length < 0:
        raise AgentV2ValidationError(
            "unknown details.length must be a non-negative integer"
        )
    _require_nullable_text(
        details["structure_hint"], "unknown details.structure_hint"
    )


@dataclass(frozen=True)
class QRPayload:
    """Backend-classified internal QR payload; the Agent never reclassifies it."""

    raw_content: str
    payload_type: PayloadType
    platform: Optional[str]
    scheme: Optional[str]
    classification_confidence: ClassificationConfidence
    details: Mapping[str, Any]

    def __post_init__(self) -> None:
        if not isinstance(self.raw_content, str) or not self.raw_content:
            raise AgentV2ValidationError("raw_content must be a non-empty string")
        if not isinstance(self.details, Mapping):
            raise AgentV2ValidationError("details must be an object")
        object.__setattr__(
            self,
            "payload_type",
            _enum_value(PayloadType, self.payload_type, "payload_type"),
        )
        object.__setattr__(
            self,
            "classification_confidence",
            _enum_value(
                ClassificationConfidence,
                self.classification_confidence,
                "classification_confidence",
            ),
        )
        object.__setattr__(self, "platform", _optional_text(self.platform, "platform"))
        object.__setattr__(self, "scheme", _optional_text(self.scheme, "scheme"))
        _validate_details(self.payload_type, self.details)
        object.__setattr__(self, "details", dict(self.details))

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "QRPayload":
        required = {
            "raw_content",
            "payload_type",
            "platform",
            "scheme",
            "classification_confidence",
            "details",
        }
        if set(value) != required:
            raise AgentV2ValidationError(
                "QRPayload must contain exactly: " + ", ".join(sorted(required))
            )
        return cls(
            raw_content=value["raw_content"],
            payload_type=value["payload_type"],
            platform=value["platform"],
            scheme=value["scheme"],
            classification_confidence=value["classification_confidence"],
            details=value["details"],
        )


@dataclass(frozen=True)
class ImageContext:
    """Factual OCR observation supplied by Backend; never a ground-truth label."""

    ocr_text: str
    extraction_status: ContextExtractionStatus
    source: ContextSource

    def __post_init__(self) -> None:
        if not isinstance(self.ocr_text, str):
            raise AgentV2ValidationError("ocr_text must be a string")
        object.__setattr__(
            self,
            "extraction_status",
            _enum_value(
                ContextExtractionStatus,
                self.extraction_status,
                "extraction_status",
            ),
        )
        object.__setattr__(
            self, "source", _enum_value(ContextSource, self.source, "source")
        )
        if (
            self.extraction_status is ContextExtractionStatus.UNAVAILABLE
            and self.source is not ContextSource.NONE
        ):
            raise AgentV2ValidationError(
                'image_context source must be "none" when extraction is unavailable'
            )
        if (
            self.source is ContextSource.NONE
            and self.extraction_status is not ContextExtractionStatus.UNAVAILABLE
        ):
            raise AgentV2ValidationError(
                'image_context source "none" is reserved for unavailable extraction'
            )

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "ImageContext":
        required = {"ocr_text", "extraction_status", "source"}
        if set(value) != required:
            raise AgentV2ValidationError(
                "ImageContext must contain exactly: " + ", ".join(sorted(required))
            )
        return cls(
            ocr_text=value["ocr_text"],
            extraction_status=value["extraction_status"],
            source=value["source"],
        )


@dataclass(frozen=True)
class ContextAssessment:
    status: ContextStatus
    image_claim: Optional[str]
    decoded_action: str
    reason: Optional[str]

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "status", _enum_value(ContextStatus, self.status, "status")
        )
        if not isinstance(self.decoded_action, str) or not self.decoded_action.strip():
            raise AgentV2ValidationError("decoded_action must be a non-empty string")
        object.__setattr__(
            self, "image_claim", _optional_text(self.image_claim, "image_claim")
        )
        object.__setattr__(self, "reason", _optional_text(self.reason, "reason"))
        if self.status is not ContextStatus.NOT_ASSESSED and (
            self.image_claim is None or self.reason is None
        ):
            raise AgentV2ValidationError(
                "match and mismatch context results require image_claim and reason"
            )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status.value,
            "image_claim": self.image_claim,
            "decoded_action": self.decoded_action,
            "reason": self.reason,
        }


@dataclass(frozen=True)
class ToolRun:
    tool_name: str
    status: ToolRunStatus
    duration_ms: int
    evidence_count: int
    error_code: Optional[str]

    def __post_init__(self) -> None:
        if not isinstance(self.tool_name, str) or not self.tool_name.strip():
            raise AgentV2ValidationError("tool_name must be a non-empty string")
        object.__setattr__(
            self, "status", _enum_value(ToolRunStatus, self.status, "status")
        )
        for name, value in (
            ("duration_ms", self.duration_ms),
            ("evidence_count", self.evidence_count),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise AgentV2ValidationError(f"{name} must be a non-negative integer")
        object.__setattr__(
            self, "error_code", _optional_text(self.error_code, "error_code")
        )
        if self.status in {ToolRunStatus.SUCCESS, ToolRunStatus.SKIPPED}:
            if self.error_code is not None:
                raise AgentV2ValidationError(
                    "successful or skipped tool runs must have error_code=null"
                )
        elif self.error_code is None:
            raise AgentV2ValidationError(
                "timeout, failed, and unavailable tool runs require error_code"
            )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tool_name": self.tool_name,
            "status": self.status.value,
            "duration_ms": self.duration_ms,
            "evidence_count": self.evidence_count,
            "error_code": self.error_code,
        }


@dataclass(frozen=True)
class Assessment:
    risk_level: RiskLevel
    risk_score: Optional[int]
    binary_prediction: Optional[int]
    summary: str
    recommendation: str
    context_assessment: ContextAssessment
    evidence: Tuple[EvidenceItem, ...]

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "risk_level", _enum_value(RiskLevel, self.risk_level, "risk_level")
        )
        if self.risk_score is not None and (
            isinstance(self.risk_score, bool)
            or not isinstance(self.risk_score, int)
            or not 0 <= self.risk_score <= 100
        ):
            raise AgentV2ValidationError(
                "risk_score must be an integer from 0 to 100 or null"
            )
        if isinstance(self.binary_prediction, bool) or self.binary_prediction not in (
            0,
            1,
            None,
        ):
            raise AgentV2ValidationError(
                "binary_prediction must be 0, 1, or null"
            )
        for name, value in (
            ("summary", self.summary),
            ("recommendation", self.recommendation),
        ):
            if not isinstance(value, str) or not value.strip():
                raise AgentV2ValidationError(f"{name} must be a non-empty string")
        if not isinstance(self.context_assessment, ContextAssessment):
            raise AgentV2ValidationError(
                "context_assessment must be a ContextAssessment"
            )
        if any(not isinstance(item, EvidenceItem) for item in self.evidence):
            raise AgentV2ValidationError("evidence must contain EvidenceItem values")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "risk_level": self.risk_level.value,
            "risk_score": self.risk_score,
            "binary_prediction": self.binary_prediction,
            "summary": self.summary,
            "recommendation": self.recommendation,
            "context_assessment": self.context_assessment.to_dict(),
            "evidence": [item.to_dict() for item in self.evidence],
        }


@dataclass(frozen=True)
class AgentResultV2:
    assessment: Assessment
    tool_runs: Tuple[ToolRun, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.assessment, Assessment):
            raise AgentV2ValidationError("assessment must be an Assessment")
        if any(not isinstance(item, ToolRun) for item in self.tool_runs):
            raise AgentV2ValidationError("tool_runs must contain ToolRun values")

    def to_dict(self) -> Dict[str, Any]:
        output = {
            "assessment": self.assessment.to_dict(),
            "tool_runs": [item.to_dict() for item in self.tool_runs],
        }
        validate_agent_result_v2(output)
        return output


QRPayloadInput = Union[QRPayload, Mapping[str, Any]]
ImageContextInput = Union[ImageContext, Mapping[str, Any]]


def coerce_qr_payload(value: QRPayloadInput) -> QRPayload:
    if isinstance(value, QRPayload):
        return value
    if not isinstance(value, Mapping):
        raise AgentV2ValidationError("payload must be a QRPayload or object")
    return QRPayload.from_mapping(value)


def coerce_image_context(value: ImageContextInput) -> ImageContext:
    if isinstance(value, ImageContext):
        return value
    if not isinstance(value, Mapping):
        raise AgentV2ValidationError("image_context must be an ImageContext or object")
    return ImageContext.from_mapping(value)


def validate_agent_result_v2(value: Mapping[str, Any]) -> None:
    """Validate the exact AgentResultV2 field names and nullable semantics."""

    if not isinstance(value, Mapping) or set(value) != {"assessment", "tool_runs"}:
        raise AgentV2ValidationError(
            "AgentResultV2 must contain exactly assessment and tool_runs"
        )
    assessment = value["assessment"]
    if not isinstance(assessment, Mapping):
        raise AgentV2ValidationError("assessment must be an object")
    assessment_keys = {
        "risk_level",
        "risk_score",
        "binary_prediction",
        "summary",
        "recommendation",
        "context_assessment",
        "evidence",
    }
    if set(assessment) != assessment_keys:
        raise AgentV2ValidationError("assessment fields do not match the contract")
    _enum_value(RiskLevel, assessment["risk_level"], "risk_level")
    score = assessment["risk_score"]
    if score is not None and (
        isinstance(score, bool) or not isinstance(score, int) or not 0 <= score <= 100
    ):
        raise AgentV2ValidationError("risk_score is invalid")
    prediction = assessment["binary_prediction"]
    if isinstance(prediction, bool) or prediction not in (0, 1, None):
        raise AgentV2ValidationError("binary_prediction is invalid")
    for name in ("summary", "recommendation"):
        if not isinstance(assessment[name], str) or not assessment[name].strip():
            raise AgentV2ValidationError(f"{name} is invalid")

    context = assessment["context_assessment"]
    if not isinstance(context, Mapping) or set(context) != {
        "status",
        "image_claim",
        "decoded_action",
        "reason",
    }:
        raise AgentV2ValidationError("context_assessment fields are invalid")
    status = _enum_value(ContextStatus, context["status"], "context status")
    if not isinstance(context["decoded_action"], str) or not context[
        "decoded_action"
    ].strip():
        raise AgentV2ValidationError("decoded_action is invalid")
    for name in ("image_claim", "reason"):
        if context[name] is not None and not isinstance(context[name], str):
            raise AgentV2ValidationError(f"{name} is invalid")
    if status is not ContextStatus.NOT_ASSESSED and (
        not context["image_claim"] or not context["reason"]
    ):
        raise AgentV2ValidationError("assessed context fields cannot be null")

    evidence = assessment["evidence"]
    if not isinstance(evidence, list):
        raise AgentV2ValidationError("evidence must be an array")
    evidence_keys = {"source", "code", "severity", "description"}
    for index, item in enumerate(evidence):
        if not isinstance(item, Mapping) or set(item) != evidence_keys:
            raise AgentV2ValidationError(f"evidence[{index}] fields are invalid")
        if any(not isinstance(item[key], str) or not item[key].strip() for key in item):
            raise AgentV2ValidationError(f"evidence[{index}] values are invalid")
        if item["severity"] not in ALLOWED_EVIDENCE_SEVERITIES:
            raise AgentV2ValidationError(f"evidence[{index}] severity is invalid")

    tool_runs = value["tool_runs"]
    if not isinstance(tool_runs, list):
        raise AgentV2ValidationError("tool_runs must be an array")
    tool_keys = {
        "tool_name",
        "status",
        "duration_ms",
        "evidence_count",
        "error_code",
    }
    for index, item in enumerate(tool_runs):
        if not isinstance(item, Mapping) or set(item) != tool_keys:
            raise AgentV2ValidationError(f"tool_runs[{index}] fields are invalid")
        status = _enum_value(ToolRunStatus, item["status"], "tool status")
        if not isinstance(item["tool_name"], str) or not item["tool_name"].strip():
            raise AgentV2ValidationError(f"tool_runs[{index}] tool_name is invalid")
        for name in ("duration_ms", "evidence_count"):
            number = item[name]
            if isinstance(number, bool) or not isinstance(number, int) or number < 0:
                raise AgentV2ValidationError(f"tool_runs[{index}] {name} is invalid")
        error_code = item["error_code"]
        if error_code is not None and (
            not isinstance(error_code, str) or not error_code.strip()
        ):
            raise AgentV2ValidationError(f"tool_runs[{index}] error_code is invalid")
        if status in {ToolRunStatus.SUCCESS, ToolRunStatus.SKIPPED}:
            if error_code is not None:
                raise AgentV2ValidationError(
                    f"tool_runs[{index}] error_code must be null"
                )
        elif error_code is None:
            raise AgentV2ValidationError(
                f"tool_runs[{index}] failure requires error_code"
            )
