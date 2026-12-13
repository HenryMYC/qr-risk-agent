"""Keep Agent unit tests independent from developer deployment secrets."""

from __future__ import annotations

from typing import Iterator

import pytest

import agent.service as service_module


_LIVE_PROVIDER_ENV = (
    "DEEPSEEK_API_KEY",
    "GOOGLE_SAFE_BROWSING_API_KEY",
    "VIRUSTOTAL_API_KEY",
    "SANDBOX_BASE_URL",
    "SANDBOX_SHARED_SECRET",
)


@pytest.fixture(autouse=True)
def isolate_live_agent_integrations(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Prevent local `.env` credentials from turning unit tests into live calls."""

    original_agent = service_module._DEFAULT_AGENT
    original_build_failed = service_module._DEFAULT_AGENT_BUILD_FAILED
    for variable in _LIVE_PROVIDER_ENV:
        monkeypatch.setenv(variable, "")
    service_module._DEFAULT_AGENT = None
    service_module._DEFAULT_AGENT_BUILD_FAILED = False
    try:
        yield
    finally:
        service_module._DEFAULT_AGENT = original_agent
        service_module._DEFAULT_AGENT_BUILD_FAILED = original_build_failed
