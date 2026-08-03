import time

from app.config import Settings
from tests.conftest import build_client, valid_agent_result
from tests.test_health_and_url_api import assert_error


class TimeoutAgent:
    def analyze_url(self, url: str):
        time.sleep(0.1)
        return valid_agent_result(url)


class InvalidOutputAgent:
    def analyze_url(self, url: str):
        result = valid_agent_result(url)
        result.pop("risk_level")
        return result


class ExplodingAgent:
    def analyze_url(self, url: str):
        raise RuntimeError("secret=/internal/path API_KEY=do-not-leak")


class UnavailableAgent:
    def analyze_url(self, url: str):
        raise ConnectionError("agent offline")


def settings_with_timeout(settings: Settings, timeout: float) -> Settings:
    return Settings(
        use_mock_agent=True,
        agent_timeout_seconds=timeout,
        agent_max_concurrency=settings.agent_max_concurrency,
        max_upload_bytes=settings.max_upload_bytes,
        cors_origins=settings.cors_origins,
        real_agent_callable="",
    )


def test_be_t08_agent_timeout_returns_504(settings: Settings) -> None:
    with build_client(settings_with_timeout(settings, 0.01), TimeoutAgent()) as client:
        response = client.post(
            "/api/analyze-url",
            json={"url": "https://www.monash.edu"},
        )

    assert_error(response, 504, "AGENT_TIMEOUT", True)


def test_be_t09_missing_agent_field_returns_502(settings: Settings) -> None:
    with build_client(settings, InvalidOutputAgent()) as client:
        response = client.post(
            "/api/analyze-url",
            json={"url": "https://www.monash.edu"},
        )

    assert_error(response, 502, "AGENT_INVALID_OUTPUT", True)


def test_be_t10_unknown_exception_returns_safe_500(settings: Settings) -> None:
    with build_client(settings, ExplodingAgent()) as client:
        response = client.post(
            "/api/analyze-url",
            json={"url": "https://www.monash.edu"},
        )

    assert_error(response, 500, "INTERNAL_ERROR", True)
    response_text = response.text.lower()
    assert "secret" not in response_text
    assert "api_key" not in response_text
    assert "internal/path" not in response_text
    assert "traceback" not in response_text


def test_agent_connection_failure_returns_503(settings: Settings) -> None:
    with build_client(settings, UnavailableAgent()) as client:
        response = client.post(
            "/api/analyze-url",
            json={"url": "https://www.monash.edu"},
        )

    assert_error(response, 503, "AGENT_UNAVAILABLE", True)
