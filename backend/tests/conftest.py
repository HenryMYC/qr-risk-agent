from typing import Any, Dict

import pytest
from fastapi.testclient import TestClient

from app.agent.service import MockAgentService
from app.config import Settings
from app.main import create_app


@pytest.fixture
def settings() -> Settings:
    return Settings(
        use_mock_agent=True,
        agent_timeout_seconds=0.5,
        agent_max_concurrency=2,
        max_upload_bytes=5 * 1024 * 1024,
        cors_origins=("http://localhost:5173",),
        real_agent_callable="",
    )


@pytest.fixture
def client(settings: Settings) -> TestClient:
    app = create_app(settings=settings, agent_service=MockAgentService())
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


def valid_agent_result(url: str = "https://www.monash.edu") -> Dict[str, Any]:
    return {
        "input_url": url,
        "final_url": url,
        "binary_prediction": 0,
        "risk_level": "low",
        "risk_score": 8,
        "summary": "No strong malicious indicators were detected.",
        "evidence": [],
        "recommendation": "Continue to use normal caution.",
    }


def build_client(settings: Settings, agent_service: object) -> TestClient:
    app = create_app(settings=settings, agent_service=agent_service)
    return TestClient(app, raise_server_exceptions=False)
