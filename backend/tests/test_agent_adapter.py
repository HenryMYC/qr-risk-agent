from app.agent.service import MockAgentService, RealAgentService, create_agent_service
from app.config import Settings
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

