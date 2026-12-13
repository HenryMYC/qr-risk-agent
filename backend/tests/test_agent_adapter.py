from dataclasses import replace
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest

from app.agent.service import MockAgentService, RealAgentService, create_agent_service
from app.config import Settings
from app.contracts.models_v2 import (
    AgentResultV2,
    ExtractionStatus,
    ImageContext,
    ImageContextSource,
)
from app.main import create_app
from app.schemas import AgentResult
from app.services.payload_classifier import classify_payload
from tests.conftest import valid_agent_result


def test_mock_agent_covers_all_frontend_risk_states() -> None:
    agent = MockAgentService()

    assert agent.analyze_url("https://www.monash.edu")["risk_level"] == "low"
    assert agent.analyze_url("https://suspicious.example.org")["risk_level"] == "medium"
    assert agent.analyze_url("https://example-phishing.test/login")["risk_level"] == "high"
    assert agent.analyze_url("https://unclassified.invalid")["risk_level"] == "unknown"


def test_real_agent_adapter_uses_the_same_callable_contract() -> None:
    def analyzer(url: str):
        return valid_agent_result(url)

    service = RealAgentService(analyzer)

    assert service.analyze_url("https://www.monash.edu") == valid_agent_result()


def test_real_legacy_adapter_preserves_web_qr_fallback() -> None:
    def analyzer(url: str):
        return valid_agent_result(url)

    service = RealAgentService(analyzer)
    payload = classify_payload("https://www.monash.edu/")
    result = service.analyze_payload(
        payload,
        ImageContext(
            ocr_text="",
            extraction_status=ExtractionStatus.UNAVAILABLE,
            source=ImageContextSource.NONE,
        ),
        str(uuid4()),
    )

    validated = AgentResultV2.parse_obj(result)
    assert validated.assessment.risk_level == "low"
    assert validated.tool_runs[0].tool_name == "legacy_url_agent"


def test_agent_factory_selects_mock_mode(settings: Settings) -> None:
    service = create_agent_service(settings)

    assert isinstance(service, MockAgentService)


def test_agent_factory_imports_root_agent_callable(
    settings: Settings,
    monkeypatch,
) -> None:
    for variable in (
        "DEEPSEEK_API_KEY",
        "GOOGLE_SAFE_BROWSING_API_KEY",
        "VIRUSTOTAL_API_KEY",
        "SANDBOX_BASE_URL",
    ):
        monkeypatch.delenv(variable, raising=False)

    from agent import service as root_agent_service

    monkeypatch.setattr(root_agent_service, "_DEFAULT_AGENT", None)
    monkeypatch.setattr(root_agent_service, "_DEFAULT_AGENT_BUILD_FAILED", False)

    real_settings = replace(
        settings,
        use_mock_agent=False,
        real_agent_callable="agent:analyze_url",
    )
    service = create_agent_service(real_settings)
    result = service.analyze_url("https://www.monash.edu")

    validated = AgentResult.parse_obj(result)
    assert validated.input_url == "https://www.monash.edu"
    assert validated.risk_level in {"low", "medium", "high", "unknown"}


@pytest.mark.parametrize(
    ("raw_payload", "expected_type", "expected_tool"),
    [
        ("https://www.monash.edu/", "web_url", "inspect_url_structure"),
        ("wxp://f2f0TOKEN", "payment", "inspect_payment_payload"),
        (
            "https://u.wechat.com/CONTACT",
            "wechat_contact_card",
            "inspect_contact_payload",
        ),
        ("demoapp://product/123", "app_deep_link", "inspect_app_deep_link"),
        ("FIT5238 Workshop", "plain_text", "inspect_plain_text_payload"),
        (
            "WIFI:T:WPA;S:CampusGuest;P:secret;;",
            "wifi",
            "inspect_wifi_payload",
        ),
        ("xyzcorp-v7://A9283/B72", "unknown", "inspect_unknown_payload"),
    ],
)
def test_real_adapter_invokes_root_multitype_agent_for_all_payload_types(
    settings: Settings,
    monkeypatch,
    raw_payload: str,
    expected_type: str,
    expected_tool: str,
) -> None:
    for variable in (
        "DEEPSEEK_API_KEY",
        "GOOGLE_SAFE_BROWSING_API_KEY",
        "VIRUSTOTAL_API_KEY",
        "SANDBOX_BASE_URL",
    ):
        monkeypatch.delenv(variable, raising=False)

    from agent import service as root_agent_service

    monkeypatch.setattr(root_agent_service, "_DEFAULT_AGENT", None)
    monkeypatch.setattr(root_agent_service, "_DEFAULT_AGENT_BUILD_FAILED", False)

    real_settings = replace(
        settings,
        use_mock_agent=False,
        real_agent_callable="agent:analyze_url",
    )
    service = create_agent_service(real_settings)
    payload = classify_payload(raw_payload)
    assert payload.payload_type == expected_type

    result = service.analyze_payload(
        payload,
        ImageContext(
            ocr_text="",
            extraction_status=ExtractionStatus.UNAVAILABLE,
            source=ImageContextSource.NONE,
        ),
        str(uuid4()),
    )

    validated = AgentResultV2.parse_obj(result)
    assert any(item.tool_name == expected_tool for item in validated.tool_runs)


def test_url_endpoint_uses_real_root_agent(
    settings: Settings,
    monkeypatch,
) -> None:
    for variable in (
        "DEEPSEEK_API_KEY",
        "GOOGLE_SAFE_BROWSING_API_KEY",
        "VIRUSTOTAL_API_KEY",
        "SANDBOX_BASE_URL",
    ):
        monkeypatch.delenv(variable, raising=False)

    from agent import service as root_agent_service

    monkeypatch.setattr(root_agent_service, "_DEFAULT_AGENT", None)
    monkeypatch.setattr(root_agent_service, "_DEFAULT_AGENT_BUILD_FAILED", False)

    real_settings = replace(
        settings,
        use_mock_agent=False,
        real_agent_callable="agent:analyze_url",
    )
    app = create_app(settings=real_settings)

    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.post(
            "/api/analyze-url",
            json={"url": "https://www.monash.edu", "source": "manual_input"},
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["success"] is True
    assert payload["input_url"] == "https://www.monash.edu"
    assert payload["risk_level"] in {"low", "medium", "high", "unknown"}
    assert set(payload) == {
        "success",
        "analysis_id",
        "input_url",
        "final_url",
        "binary_prediction",
        "risk_level",
        "risk_score",
        "summary",
        "evidence",
        "recommendation",
    }
