import asyncio
from concurrent.futures import Executor
import importlib
from typing import Any, Callable, Dict, Optional, Protocol

from pydantic import ValidationError

from app.config import Settings
from app.contracts.models_v2 import AgentResultV2, ImageContext, PayloadType
from app.exceptions import (
    AppError,
    agent_invalid_output,
    agent_timeout,
    agent_unavailable,
    internal_error,
)
from app.schemas import AgentResult
from app.services.payload_classifier import QRPayloadInternal


class AgentService(Protocol):
    def analyze_url(self, url: str) -> Dict[str, Any]:
        ...

    def analyze_payload(
        self,
        payload: QRPayloadInternal,
        image_context: ImageContext,
        analysis_id: str,
    ) -> Dict[str, Any]:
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

    def analyze_payload(
        self,
        payload: QRPayloadInternal,
        image_context: ImageContext,
        analysis_id: str,
    ) -> Dict[str, Any]:
        """Return a contract-shaped local result for all seven payload types.

        The mock deliberately leaves semantic context comparison unresolved;
        the real Agent owns that decision.  Web URLs reuse the Iteration 1
        mock so existing URL demonstrations remain representative.
        """

        if payload.payload_type == PayloadType.WEB_URL:
            legacy_result = self.analyze_url(payload.raw_content.strip())
            return _legacy_to_v2_result(legacy_result, payload)

        return {
            "assessment": {
                "risk_level": "unknown",
                "risk_score": None,
                "binary_prediction": None,
                "summary": "The payload was decoded, but its risk could not be determined reliably.",
                "recommendation": "Do not execute this payload. Verify the intended action through an independent channel.",
                "context_assessment": {
                    "status": "not_assessed",
                    "image_claim": None,
                    "decoded_action": _decoded_action(payload),
                    "reason": "Semantic image-to-payload comparison is delegated to the Agent.",
                },
                "evidence": [],
            },
            "tool_runs": [
                {
                    "tool_name": "mock_payload_agent",
                    "status": "success",
                    "duration_ms": 0,
                    "evidence_count": 0,
                    "error_code": None,
                }
            ],
        }


class RealAgentService:
    def __init__(
        self,
        analyzer: Callable[[str], Dict[str, Any]],
        payload_analyzer: Optional[
            Callable[[Dict[str, Any], Dict[str, Any], str], Dict[str, Any]]
        ] = None,
    ) -> None:
        self._analyzer = analyzer
        self._payload_analyzer = payload_analyzer

    def analyze_url(self, url: str) -> Dict[str, Any]:
        return self._analyzer(url)

    def analyze_payload(
        self,
        payload: QRPayloadInternal,
        image_context: ImageContext,
        analysis_id: str,
    ) -> Dict[str, Any]:
        if self._payload_analyzer is None:
            if payload.payload_type == PayloadType.WEB_URL:
                try:
                    legacy_result = AgentResult.parse_obj(
                        self.analyze_url(payload.raw_content.strip())
                    )
                except (ValidationError, TypeError) as exc:
                    raise agent_invalid_output() from exc
                return _legacy_to_v2_result(legacy_result.dict(), payload)
            raise agent_unavailable()
        return self._payload_analyzer(
            _agent_payload_input(payload),
            _agent_image_context_input(image_context),
            analysis_id,
        )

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
        payload_analyzer = getattr(module, "analyze_payload", None)
        return cls(
            analyzer,
            payload_analyzer if callable(payload_analyzer) else None,
        )


def create_agent_service(settings: Settings) -> AgentService:
    if settings.use_mock_agent:
        return MockAgentService()
    return RealAgentService.from_import_path(settings.real_agent_callable)


def _agent_payload_input(payload: QRPayloadInternal) -> Dict[str, Any]:
    """Convert Backend facts to the frozen root-Agent input contract."""

    payload_type = PayloadType(payload.payload_type)
    return {
        "raw_content": payload.raw_content,
        "payload_type": payload_type.value,
        "platform": payload.platform,
        "scheme": payload.scheme,
        "classification_confidence": payload.classification_confidence.value,
        "details": _agent_payload_details(payload, payload_type),
    }


def _agent_payload_details(
    payload: QRPayloadInternal,
    payload_type: PayloadType,
) -> Dict[str, Any]:
    if payload_type == PayloadType.WEB_URL:
        return {
            "normalized_url": payload.raw_content.strip(),
            "final_url": None,
        }
    if payload_type == PayloadType.PAYMENT:
        return {"action": "payment", "payment_kind": None}
    if payload_type == PayloadType.WECHAT_CONTACT_CARD:
        return {"action": "add_contact"}
    if payload_type == PayloadType.APP_DEEP_LINK:
        host = payload.details.get("host")
        return {
            "host": host,
            "path": payload.details.get("path"),
            "action_hint": f"open {host}" if host else None,
        }
    if payload_type == PayloadType.PLAIN_TEXT:
        return {"text_length": int(payload.details.get("length", 0))}
    if payload_type == PayloadType.WIFI:
        return {
            "ssid": payload.details.get("ssid") or None,
            "security": payload.details.get("security") or None,
            "hidden": payload.details.get("hidden"),
            "password_present": bool(payload.details.get("password_present")),
        }
    return {
        "length": len(payload.raw_content.strip()),
        "structure_hint": payload.details.get("reason"),
    }


def _agent_image_context_input(image_context: ImageContext) -> Dict[str, Any]:
    return {
        "ocr_text": image_context.ocr_text,
        "extraction_status": image_context.extraction_status,
        "source": image_context.source,
    }


def _decoded_action(payload: QRPayloadInternal) -> str:
    """Describe the observable action without returning a sensitive payload."""

    return {
        PayloadType.WEB_URL: "open web page",
        PayloadType.PAYMENT: "initiate payment",
        PayloadType.WECHAT_CONTACT_CARD: "open WeChat contact",
        PayloadType.APP_DEEP_LINK: "open app deep link",
        PayloadType.PLAIN_TEXT: "display plain text",
        PayloadType.WIFI: "connect to Wi-Fi",
        PayloadType.UNKNOWN: "unrecognised payload action",
    }[payload.payload_type]


def _legacy_to_v2_result(
    legacy_result: Dict[str, Any],
    payload: QRPayloadInternal,
) -> Dict[str, Any]:
    """Adapt the frozen URL Agent result to the V2 Agent boundary."""

    return {
        "assessment": {
            "risk_level": legacy_result["risk_level"],
            "risk_score": legacy_result["risk_score"],
            "binary_prediction": legacy_result["binary_prediction"],
            "summary": legacy_result["summary"],
            "recommendation": legacy_result["recommendation"],
            "context_assessment": {
                "status": "not_assessed",
                "image_claim": None,
                "decoded_action": _decoded_action(payload),
                "reason": "Legacy URL Agent does not provide image context comparison.",
            },
            "evidence": legacy_result["evidence"],
        },
        "tool_runs": [
            {
                "tool_name": "legacy_url_agent",
                "status": "success",
                "duration_ms": 0,
                "evidence_count": len(legacy_result["evidence"]),
                "error_code": None,
            }
        ],
    }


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


async def run_agent_v2(
    service: AgentService,
    payload: QRPayloadInternal,
    image_context: ImageContext,
    analysis_id: str,
    timeout_seconds: float,
    executor: Executor,
    limiter: asyncio.Semaphore,
) -> AgentResultV2:
    """Invoke the frozen V2 Agent boundary without changing ``agent/``."""

    def invoke() -> Dict[str, Any]:
        analyze_payload = getattr(service, "analyze_payload", None)
        if callable(analyze_payload):
            return analyze_payload(payload, image_context, analysis_id)
        if payload.payload_type == PayloadType.WEB_URL:
            analyze_url = getattr(service, "analyze_url", None)
            if callable(analyze_url):
                try:
                    legacy_result = AgentResult.parse_obj(
                        analyze_url(payload.raw_content.strip())
                    )
                except (ValidationError, TypeError) as exc:
                    raise agent_invalid_output() from exc
                return _legacy_to_v2_result(legacy_result.dict(), payload)
        raise agent_unavailable()

    async def execute_limited() -> Dict[str, Any]:
        await limiter.acquire()
        loop = asyncio.get_running_loop()
        try:
            future = loop.run_in_executor(executor, invoke)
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
        result = AgentResultV2.parse_obj(raw_result)
        if (payload.payload_type != PayloadType.WEB_URL
                and result.assessment.binary_prediction is not None):
            raise agent_invalid_output()
        return result
    except (ValidationError, TypeError) as exc:
        raise agent_invalid_output() from exc
