import asyncio
from concurrent.futures import Executor
import importlib
from typing import Any, Callable, Dict, Protocol

from pydantic import ValidationError

from app.config import Settings
from app.exceptions import (
    AppError,
    agent_invalid_output,
    agent_timeout,
    agent_unavailable,
    internal_error,
)
from app.schemas import AgentResult


class AgentService(Protocol):
    def analyze_url(self, url: str) -> Dict[str, Any]:
        ...


class MockAgentService:
    def analyze_url(self, url: str) -> Dict[str, Any]:
        lowered = url.lower()
        high_signals = ("phishing", "verify-account", "login-secure", ".test")
        medium_signals = ("suspicious", "xn--", "redirect", "short-link")
        low_hosts = ("monash.edu", "example.com")

        if any(signal in lowered for signal in high_signals):
            prediction, level, score = 1, "high", 88
            summary = "The URL is assessed as potentially malicious."
            recommendation = "Do not open the link or enter personal information."
        elif any(host in lowered for host in low_hosts):
            prediction, level, score = 0, "low", 8
            summary = "No strong malicious indicators were detected."
            recommendation = "The link appears low risk. Continue to use normal caution."
        elif any(signal in lowered for signal in medium_signals):
            prediction, level, score = None, "medium", 55
            summary = "The URL contains indicators that require additional caution."
            recommendation = "Verify the destination before opening the link."
        else:
            prediction, level, score = None, "unknown", 50
            summary = "There is not enough information to classify this URL reliably."
            recommendation = "Do not enter sensitive information until the link is verified."

        return {
            "input_url": url,
            "final_url": url,
            "binary_prediction": prediction,
            "risk_level": level,
            "risk_score": score,
            "summary": summary,
            "evidence": [],
            "recommendation": recommendation,
        }


class RealAgentService:
    def __init__(self, analyzer: Callable[[str], Dict[str, Any]]) -> None:
        self._analyzer = analyzer

    def analyze_url(self, url: str) -> Dict[str, Any]:
        return self._analyzer(url)

    @classmethod
    def from_import_path(cls, import_path: str) -> "RealAgentService":
        if not import_path or ":" not in import_path:
            raise agent_unavailable()

        module_name, function_name = import_path.rsplit(":", 1)
        try:
            module = importlib.import_module(module_name)
            analyzer = getattr(module, function_name)
        except (ImportError, AttributeError) as exc:
            raise agent_unavailable() from exc

        if not callable(analyzer):
            raise agent_unavailable()
        return cls(analyzer)


def create_agent_service(settings: Settings) -> AgentService:
    if settings.use_mock_agent:
        return MockAgentService()
    return RealAgentService.from_import_path(settings.real_agent_callable)


async def run_agent(
    service: AgentService,
    url: str,
    timeout_seconds: float,
    executor: Executor,
    limiter: asyncio.Semaphore,
) -> AgentResult:
    async def execute_limited() -> Dict[str, Any]:
        await limiter.acquire()
        loop = asyncio.get_running_loop()
        try:
            future = loop.run_in_executor(executor, service.analyze_url, url)
        except Exception:
            limiter.release()
            raise

        def release_slot(completed: asyncio.Future) -> None:
            limiter.release()
            if not completed.cancelled():
                completed.exception()

        future.add_done_callback(release_slot)
        return await asyncio.shield(future)

    try:
        raw_result = await asyncio.wait_for(
            execute_limited(),
            timeout=timeout_seconds,
        )
    except asyncio.TimeoutError as exc:
        raise agent_timeout() from exc
    except AppError:
        raise
    except (ConnectionError, OSError) as exc:
        raise agent_unavailable() from exc
    except Exception as exc:
        raise internal_error() from exc

    try:
        return AgentResult.parse_obj(raw_result)
    except (ValidationError, TypeError) as exc:
        raise agent_invalid_output() from exc
