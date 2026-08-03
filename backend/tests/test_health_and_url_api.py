import pytest
from fastapi.testclient import TestClient


def assert_error(response, status_code: int, code: str, retryable: bool) -> None:
    assert response.status_code == status_code
    assert response.json() == {
        "success": False,
        "error": {
            "code": code,
            "message": response.json()["error"]["message"],
            "retryable": retryable,
        },
    }
    assert response.json()["error"]["message"]


def test_be_t01_health_returns_agent_mode(client: TestClient) -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "agent_mode": "mock"}


def test_be_t02_valid_url_returns_complete_schema(client: TestClient) -> None:
    response = client.post(
        "/api/analyze-url",
        json={"url": "https://www.monash.edu", "source": "manual_input"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["success"] is True
    assert payload["analysis_id"].startswith("a-")
    assert payload["input_url"] == "https://www.monash.edu"
    assert payload["final_url"] == "https://www.monash.edu"
    assert payload["binary_prediction"] == 0
    assert payload["risk_level"] == "low"
    assert payload["risk_score"] == 8
    assert isinstance(payload["summary"], str)
    assert payload["evidence"] == []
    assert isinstance(payload["recommendation"], str)


def test_be_t03_missing_url_returns_invalid_url(client: TestClient) -> None:
    response = client.post("/api/analyze-url", json={})

    assert_error(response, 422, "INVALID_URL", False)


@pytest.mark.parametrize(
    "url",
    ["", "   ", "ftp://example.com", "javascript:alert(1)", "https://"],
)
def test_be_t04_invalid_url_or_protocol_is_rejected(
    client: TestClient,
    url: str,
) -> None:
    response = client.post("/api/analyze-url", json={"url": url})

    assert_error(response, 422, "INVALID_URL", False)


def test_openapi_contains_only_the_three_frozen_endpoints(client: TestClient) -> None:
    response = client.get("/openapi.json")

    assert response.status_code == 200
    paths = set(response.json()["paths"])
    assert paths == {"/api/health", "/api/analyze-url", "/api/analyze-qr"}


def test_cors_allows_configured_frontend_origin(client: TestClient) -> None:
    response = client.options(
        "/api/analyze-url",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"

