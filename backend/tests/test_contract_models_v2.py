from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.contracts.models_v2 import (
    AnalysisMeta,
    AnalysisResponseV2,
    Assessment,
    CacheScope,
    ClassificationConfidence,
    ContextAssessment,
    ContextAssessmentStatus,
    EvidenceItem,
    EvidenceSeverity,
    ErrorResponseV2,
    ExtractionStatus,
    ImageContext,
    ImageContextSource,
    PayloadType,
    PayloadView,
    RiskLevel,
    ToolRun,
    ToolRunStatus,
)


def payload_view() -> dict:
    return {
        "payload_type": "wifi",
        "platform": "generic",
        "scheme": "WIFI",
        "display_content": "WIFI:T:WPA;S:DemoConference;P:[REDACTED];;",
        "classification_confidence": "high",
        "details": {
            "ssid": "DemoConference",
            "security": "WPA",
            "hidden": False,
            "password_present": True,
        },
    }


def assessment() -> dict:
    return {
        "risk_level": "unknown",
        "risk_score": None,
        "binary_prediction": None,
        "summary": "A Wi-Fi configuration QR code was detected.",
        "recommendation": "Confirm that the network name is expected before connecting.",
        "context_assessment": {
            "status": "match",
            "image_claim": "connect to conference Wi-Fi",
            "decoded_action": "configure Wi-Fi network DemoConference",
            "reason": "The visible instruction and decoded action are consistent.",
        },
        "evidence": [],
    }


def analysis_response() -> dict:
    return {
        "success": True,
        "analysis_id": str(uuid4()),
        "payload": payload_view(),
        "image_context": {
            "ocr_text": "Conference Wi-Fi - Scan to connect",
            "extraction_status": "success",
            "source": "ocr",
        },
        "assessment": assessment(),
        "tool_runs": [],
        "meta": {
            "cache_hit": False,
            "cache_scope": "none",
            "total_duration_ms": 184,
            "analysis_version": "i2-v1",
        },
    }


def test_payload_type_enum_is_exactly_frozen() -> None:
    assert {item.value for item in PayloadType} == {
        "web_url",
        "payment",
        "wechat_contact_card",
        "app_deep_link",
        "plain_text",
        "wifi",
        "unknown",
    }


def test_canonical_v2_response_parses_and_preserves_required_nulls() -> None:
    parsed = AnalysisResponseV2.parse_obj(analysis_response())

    assert parsed.success is True
    assert parsed.payload.payload_type == "wifi"
    assert parsed.assessment.risk_score is None
    assert parsed.assessment.binary_prediction is None
    assert parsed.dict()["payload"]["platform"] == "generic"


def test_required_nullable_fields_cannot_be_omitted() -> None:
    payload = payload_view()
    payload.pop("platform")
    with pytest.raises(ValidationError):
        PayloadView.parse_obj(payload)

    context = {
        "ocr_text": "",
        "extraction_status": "empty",
        "source": "ocr",
    }
    assert ImageContext.parse_obj(context).ocr_text == ""

    context_assessment = {
        "status": "not_assessed",
        "image_claim": None,
        "decoded_action": "unknown action",
        "reason": None,
    }
    assert ContextAssessment.parse_obj(context_assessment).reason is None


@pytest.mark.parametrize(
    "model,field,value",
    [
        (PayloadView, "payload_type", "safe"),
        (ImageContext, "extraction_status", "failed"),
        (ContextAssessment, "status", "unknown"),
        (EvidenceItem, "severity", "critical"),
        (ToolRun, "status", "running"),
        (AnalysisMeta, "cache_scope", "redis"),
        (Assessment, "risk_level", "safe"),
    ],
)
def test_frozen_enum_values_are_rejected(model, field: str, value: str) -> None:
    if model is PayloadView:
        payload = payload_view()
    elif model is ImageContext:
        payload = {
            "ocr_text": "",
            "extraction_status": "empty",
            "source": "none",
        }
    elif model is ContextAssessment:
        payload = {
            "status": "not_assessed",
            "image_claim": None,
            "decoded_action": "unknown",
            "reason": None,
        }
    elif model is EvidenceItem:
        payload = {
            "source": "qr_payload",
            "code": "unknown",
            "severity": "info",
            "description": "An observation.",
        }
    elif model is ToolRun:
        payload = {
            "tool_name": "sandbox",
            "status": "skipped",
            "duration_ms": 0,
            "evidence_count": 0,
            "error_code": None,
        }
    elif model is AnalysisMeta:
        payload = {
            "cache_hit": False,
            "cache_scope": "none",
            "total_duration_ms": 0,
            "analysis_version": "i2-v1",
        }
    else:
        payload = assessment()
    payload[field] = value

    with pytest.raises(ValidationError):
        model.parse_obj(payload)


@pytest.mark.parametrize("field,value", [("total_duration_ms", -1), ("duration_ms", -1)])
def test_durations_are_non_negative(field: str, value: int) -> None:
    if field == "total_duration_ms":
        payload = {
            "cache_hit": False,
            "cache_scope": "none",
            "total_duration_ms": value,
            "analysis_version": "i2-v1",
        }
        with pytest.raises(ValidationError):
            AnalysisMeta.parse_obj(payload)
    else:
        payload = {
            "tool_name": "sandbox",
            "status": "skipped",
            "duration_ms": value,
            "evidence_count": 0,
            "error_code": None,
        }
        with pytest.raises(ValidationError):
            ToolRun.parse_obj(payload)


def test_risk_score_is_strict_and_binary_boolean_is_rejected() -> None:
    for value in (-1, 101, 8.5, "8"):
        candidate = assessment()
        candidate["risk_score"] = value
        with pytest.raises(ValidationError):
            Assessment.parse_obj(candidate)

    candidate = assessment()
    candidate["binary_prediction"] = True
    with pytest.raises(ValidationError):
        Assessment.parse_obj(candidate)


def test_v2_analysis_id_must_be_uuid() -> None:
    candidate = analysis_response()
    candidate["analysis_id"] = "a-not-a-uuid"
    with pytest.raises(ValidationError):
        AnalysisResponseV2.parse_obj(candidate)


def test_strict_models_reject_extra_public_fields() -> None:
    candidate = analysis_response()
    candidate["unexpected"] = "ground-truth"
    with pytest.raises(ValidationError):
        AnalysisResponseV2.parse_obj(candidate)


def test_error_response_has_frozen_shape() -> None:
    parsed = ErrorResponseV2.parse_obj(
        {
            "success": False,
            "error": {
                "code": "QR_NOT_FOUND",
                "message": "No readable QR code was found in the image.",
                "retryable": False,
            },
        }
    )

    assert parsed.success is False
    assert parsed.error.code == "QR_NOT_FOUND"


def test_contract_enums_use_lowercase_wire_values() -> None:
    assert ClassificationConfidence.HIGH.value == "high"
    assert ExtractionStatus.UNAVAILABLE.value == "unavailable"
    assert ImageContextSource.NONE.value == "none"
    assert RiskLevel.UNKNOWN.value == "unknown"
    assert ContextAssessmentStatus.NOT_ASSESSED.value == "not_assessed"
    assert EvidenceSeverity.UNKNOWN.value == "unknown"
    assert ToolRunStatus.SKIPPED.value == "skipped"
    assert CacheScope.TOOL_OBSERVATION.value == "tool_observation"
