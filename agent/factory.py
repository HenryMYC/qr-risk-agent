"""Environment-driven construction of the live DeepSeek + tool Agent."""

from __future__ import annotations

import math
import os

from .deepseek import DeepSeekOrchestrator
from .providers import GoogleSafeBrowsingProvider, SandboxHTTPProvider
from .service import URLRiskAgent


def _truthy(value: str, default: bool) -> bool:
    if not value:
        return default
    normalised = value.strip().lower()
    if normalised in {"1", "true", "yes", "on"}:
        return True
    if normalised in {"0", "false", "no", "off"}:
        return False
    return default


def _float_env(name: str, default: float, minimum: float, maximum: float) -> float:
    try:
        value = float(os.getenv(name, str(default)))
    except ValueError:
        return default
    if not math.isfinite(value) or not minimum <= value <= maximum:
        return default
    return value


def _int_env(name: str, default: int, minimum: int, maximum: int) -> int:
    try:
        value = int(os.getenv(name, str(default)))
    except ValueError:
        return default
    return value if minimum <= value <= maximum else default


def build_agent_from_env() -> URLRiskAgent:
    """Build optional live integrations while keeping the local path credential-free."""

    deepseek_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
    sandbox_url = os.getenv("SANDBOX_BASE_URL", "").strip()
    safe_browsing_key = os.getenv("GOOGLE_SAFE_BROWSING_API_KEY", "").strip()
    require_sandbox = _truthy(os.getenv("AGENT_REQUIRE_SANDBOX", "true"), True)
    max_tool_calls = _int_env("AGENT_MAX_TOOL_CALLS", 3, 1, 10)
    if sandbox_url and require_sandbox:
        max_tool_calls = max(2, max_tool_calls)

    orchestrator = None
    if deepseek_key:
        orchestrator = DeepSeekOrchestrator(
            deepseek_key,
            model=os.getenv("DEEPSEEK_MODEL", "deepseek-v4-flash").strip()
            or "deepseek-v4-flash",
            base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
            timeout_seconds=_float_env(
                "DEEPSEEK_TIMEOUT_SECONDS", 35.0, 1.0, 120.0
            ),
        )

    reputation_provider = None
    if safe_browsing_key:
        reputation_provider = GoogleSafeBrowsingProvider(
            safe_browsing_key,
            timeout_seconds=_float_env(
                "REPUTATION_TIMEOUT_SECONDS", 8.0, 0.5, 60.0
            ),
        )

    sandbox_provider = None
    if sandbox_url:
        sandbox_provider = SandboxHTTPProvider(
            sandbox_url,
            shared_secret=os.getenv("SANDBOX_SHARED_SECRET", ""),
            timeout_seconds=_float_env(
                "SANDBOX_TIMEOUT_SECONDS", 20.0, 1.0, 120.0
            ),
        )

    return URLRiskAgent(
        reputation_provider=reputation_provider,
        sandbox_provider=sandbox_provider,
        orchestrator=orchestrator,
        max_tool_calls=max_tool_calls,
        require_sandbox=require_sandbox,
    )
