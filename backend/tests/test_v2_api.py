from io import BytesIO
import time
from uuid import UUID
from dataclasses import replace

import pytest
import qrcode
from fastapi.testclient import TestClient

from app.contracts.models_v2 import ExtractionStatus, ImageContext, ImageContextSource
from tests.conftest import build_client
from tests.test_health_and_url_api import assert_error


def make_qr_png(raw: str) -> bytes:
    output = BytesIO()
    qrcode.make(raw).save(output, format="PNG")
    return output.getvalue()


def valid_v2_result(decoded_action: str = "display plain text"):
    return {
        "assessment": {
            "risk_level": "unknown",
            "risk_score": None,
            "binary_prediction": None,
            "summary": "The payload requires verification.",
            "recommendation": "Verify the intended action independently.",
            "context_assessment": {
                "status": "not_assessed",
                "image_claim": None,
                "decoded_action": decoded_action,
                "reason": None,
            },
            "evidence": [],
        },
        "tool_runs": [
            {
                "tool_name": "test_agent",
                "status": "success",
                "duration_ms": 1,
                "evidence_count": 0,
                "error_code": None,
            }
        ],
    }


class CapturingV2Agent:
    def __init__(self) -> None:
        self.payload = None
        self.image_context = None
        self.analysis_id = None

    def analyze_payload(self, payload, image_context, analysis_id):
        self.payload = payload
        self.image_context = image_context
        self.analysis_id = analysis_id
        return valid_v2_result("initiate payment")


class InvalidV2Agent:
    def analyze_payload(self, payload, image_context, analysis_id):
        return {"assessment": {"risk_level": "safe"}, "tool_runs": []}


class TimeoutV2Agent:
    def analyze_payload(self, payload, image_context, analysis_id):
        time.sleep(0.1)
        return valid_v2_result()


class UnavailableV2Agent:
    def analyze_payload(self, payload, image_context, analysis_id):
        raise ConnectionError("agent offline")


class LegacyOnlyAgent:
    def analyze_url(self, url):
        raise AssertionError("non-web payload must not enter the legacy URL adapter")


def test_v2_adapter_receives_internal_payload_and_image_context(settings) -> None:
    agent = CapturingV2Agent()
    with build_client(settings, agent) as client:
        response = client.post(
            "/api/analyze-qr",
            files={"file": ("payment.png", make_qr_png("wxp://f2f0TOKEN"), "image/png")},
        )

    assert response.status_code == 200
    assert agent.payload.raw_content == "wxp://f2f0TOKEN"
    assert agent.payload.payload_type == "payment"
    assert agent.image_context is not None
    UUID(agent.analysis_id)
    assert response.json()["assessment"]["context_assessment"]["status"] == "not_assessed"


def test_payment_public_view_redacts_token(client: TestClient) -> None:
    response = client.post(
        "/api/analyze-qr",
        files={"file": ("payment.png", make_qr_png("wxp://f2f0SECRET_TOKEN"), "image/png")},
    )

    assert response.status_code == 200
    body = response.text
    assert "SECRET_TOKEN" not in body
    assert response.json()["payload"]["details"] == {
        "action": "payment",
        "payment_kind": None,
    }
    assert "mock" not in response.json()["assessment"]["summary"].lower()


@pytest.mark.parametrize(
    "raw,expected_type,expected_details",
    [
        (
            "https://www.monash.edu/study?private=token",
            "web_url",
            {
                "normalized_url": "https://www.monash.edu/study",
                "final_url": None,
            },
        ),
        (
            "wxp://f2f0SECRET_TOKEN",
            "payment",
            {"action": "payment", "payment_kind": None},
        ),
        (
            "https://u.wechat.com/SECRET_CONTACT",
            "wechat_contact_card",
            {"action": "add_contact"},
        ),
        (
            "demoapp://product/123?token=secret",
            "app_deep_link",
            {"host": "product", "path": "/123", "action_hint": "open product"},
        ),
        (
            "FIT5238 Workshop",
            "plain_text",
            {"text_length": 16},
        ),
        (
            "WIFI:T:WPA;S:DemoConference;P:SECRET_PASSWORD;H:false;;",
            "wifi",
            {
                "ssid": "DemoConference",
                "security": "WPA",
                "hidden": False,
                "password_present": True,
            },
        ),
        (
            "xyzcorp-v7://A9283/B72",
            "unknown",
            {
                "length": 22,
                "structure_hint": "unsupported_uri_scheme",
            },
        ),
    ],
)
def test_public_payload_details_follow_frozen_contract(
    client: TestClient,
    raw: str,
    expected_type: str,
    expected_details: dict,
) -> None:
    response = client.post(
        "/api/analyze-qr",
        files={"file": ("payload.png", make_qr_png(raw), "image/png")},
    )

    assert response.status_code == 200
    payload = response.json()["payload"]
    assert payload["payload_type"] == expected_type
    assert payload["details"] == expected_details
    assert "SECRET" not in response.text


def test_ocr_unavailable_does_not_block_qr_analysis(client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr(
        "app.api.routes.extract_image_context",
        lambda _image_bytes: ImageContext(
            ocr_text="",
            extraction_status=ExtractionStatus.UNAVAILABLE,
            source=ImageContextSource.NONE,
        ),
    )

    response = client.post(
        "/api/analyze-qr",
        files={"file": ("text.png", make_qr_png("FIT5238 Workshop"), "image/png")},
    )

    assert response.status_code == 200
    assert response.json()["image_context"]["extraction_status"] == "unavailable"
    assert response.json()["payload"]["payload_type"] == "plain_text"


def test_non_web_payload_without_v2_agent_is_unavailable(settings) -> None:
    with build_client(settings, LegacyOnlyAgent()) as client:
        response = client.post(
            "/api/analyze-qr",
            files={"file": ("app.png", make_qr_png("demoapp://product/123"), "image/png")},
        )

    assert_error(response, 503, "AGENT_UNAVAILABLE", True)


def test_invalid_v2_agent_output_returns_502(settings) -> None:
    with build_client(settings, InvalidV2Agent()) as client:
        response = client.post(
            "/api/analyze-qr",
            files={"file": ("text.png", make_qr_png("plain text"), "image/png")},
        )

    assert_error(response, 502, "AGENT_INVALID_OUTPUT", True)


def test_v2_agent_timeout_returns_504(settings) -> None:
    with build_client(replace(settings, agent_timeout_seconds=0.01), TimeoutV2Agent()) as client:
        response = client.post(
            "/api/analyze-qr",
            files={"file": ("text.png", make_qr_png("plain text"), "image/png")},
        )

    assert_error(response, 504, "AGENT_TIMEOUT", True)


def test_v2_agent_connection_failure_returns_503(settings) -> None:
    with build_client(settings, UnavailableV2Agent()) as client:
        response = client.post(
            "/api/analyze-qr",
            files={"file": ("text.png", make_qr_png("plain text"), "image/png")},
        )

    assert_error(response, 503, "AGENT_UNAVAILABLE", True)


def test_non_web_binary_prediction_is_rejected_at_agent_boundary(settings) -> None:
    class WebOnlyAgent:
        def analyze_payload(self, payload, image_context, analysis_id):
            result = valid_v2_result()
            result["assessment"].update(risk_level="low", risk_score=9, binary_prediction=0)
            return result

    with build_client(settings, WebOnlyAgent()) as client:
        response = client.post(
            "/api/analyze-qr",
            files={"file": ("text.png", make_qr_png("plain text"), "image/png")},
        )
    assert_error(response, 502, "AGENT_INVALID_OUTPUT", True)
