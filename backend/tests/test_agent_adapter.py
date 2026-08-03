from dataclasses import replace

from fastapi.testclient import TestClient

from app.agent.service import MockAgentService, RealAgentService, create_agent_service
from app.config import Settings
from app.main import create_app
from app.schemas import AgentResult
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
