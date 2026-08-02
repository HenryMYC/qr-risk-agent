"""Typed output contract shared by the Agent and backend adapter."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Mapping, Optional, Tuple, TypedDict


class RiskLevel(str, Enum):
    """Risk values frozen by the Iteration 1 API contract."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    UNKNOWN = "unknown"


class AgentOutput(TypedDict):
    """The exact dictionary returned by ``analyze_url``."""

    input_url: str
    final_url: Optional[str]
    binary_prediction: Optional[int]
    risk_level: str
    risk_score: int
    summary: str
    evidence: List[Dict[str, str]]
    recommendation: str


REQUIRED_OUTPUT_KEYS: Tuple[str, ...] = (
    "input_url",
    "final_url",
    "binary_prediction",
    "risk_level",
    "risk_score",
    "summary",
    "evidence",
    "recommendation",
)
REQUIRED_EVIDENCE_KEYS = frozenset({"source", "code", "severity", "description"})
ALLOWED_EVIDENCE_SEVERITIES = frozenset(
    {"info", "low", "medium", "high", "unknown"}
)


class AgentOutputValidationError(ValueError):
    """Raised when an Agent result cannot satisfy the backend contract."""


@dataclass(frozen=True)
class EvidenceItem:
    """A sanitised, user-safe observation produced by an approved tool."""

    source: str
    code: str
    severity: str
    description: str

    def __post_init__(self) -> None:
        if not self.source.strip():
            raise ValueError("Evidence source must be non-empty")
        if not self.code.strip():
            raise ValueError("Evidence code must be non-empty")
        if self.severity not in ALLOWED_EVIDENCE_SEVERITIES:
            raise ValueError("Unsupported evidence severity")
        if not self.description.strip():
            raise ValueError("Evidence description must be non-empty")

    def to_dict(self) -> Dict[str, str]:
        return {
            "source": self.source,
            "code": self.code,
            "severity": self.severity,
            "description": self.description,
        }


@dataclass(frozen=True)
class AgentResult:
    """Internal immutable representation of a contract-compliant result."""

    input_url: str
    final_url: Optional[str]
    binary_prediction: Optional[int]
    risk_level: RiskLevel
    risk_score: int
    summary: str
    evidence: Tuple[EvidenceItem, ...]
    recommendation: str

    def to_dict(self) -> AgentOutput:
        output: AgentOutput = {
            "input_url": self.input_url,
            "final_url": self.final_url,
            "binary_prediction": self.binary_prediction,
            "risk_level": self.risk_level.value,
            "risk_score": self.risk_score,
            "summary": self.summary,
            "evidence": [item.to_dict() for item in self.evidence],
            "recommendation": self.recommendation,
        }
        validate_agent_output(output)
        return output


def validate_agent_output(value: Mapping[str, Any]) -> None:
    """Validate the frozen Agent output schema without external dependencies."""

    missing = [key for key in REQUIRED_OUTPUT_KEYS if key not in value]
    if missing:
        raise AgentOutputValidationError(
            "Agent output is missing required keys: " + ", ".join(missing)
        )

    extra = [key for key in value if key not in REQUIRED_OUTPUT_KEYS]
    if extra:
        raise AgentOutputValidationError(
            "Agent output contains unexpected keys: " + ", ".join(extra)
        )

    if not isinstance(value["input_url"], str):
        raise AgentOutputValidationError("input_url must be a string")

    final_url = value["final_url"]
    if final_url is not None and not isinstance(final_url, str):
        raise AgentOutputValidationError("final_url must be a string or null")

    prediction = value["binary_prediction"]
    if isinstance(prediction, bool) or prediction not in (0, 1, None):
        raise AgentOutputValidationError("binary_prediction must be 0, 1, or null")

    allowed_levels = {level.value for level in RiskLevel}
    if value["risk_level"] not in allowed_levels:
        raise AgentOutputValidationError(
            "risk_level must be low, medium, high, or unknown"
        )

    score = value["risk_score"]
    if isinstance(score, bool) or not isinstance(score, int) or not 0 <= score <= 100:
        raise AgentOutputValidationError("risk_score must be an integer from 0 to 100")

    if not isinstance(value["summary"], str) or not value["summary"].strip():
        raise AgentOutputValidationError("summary must be a non-empty string")

    evidence = value["evidence"]
    if not isinstance(evidence, list):
        raise AgentOutputValidationError("evidence must be an array of objects")
    for index, item in enumerate(evidence):
        if not isinstance(item, dict):
            raise AgentOutputValidationError(f"evidence[{index}] must be an object")
        if set(item) != REQUIRED_EVIDENCE_KEYS:
            raise AgentOutputValidationError(
                f"evidence[{index}] must contain exactly: "
                + ", ".join(sorted(REQUIRED_EVIDENCE_KEYS))
            )
        if any(not isinstance(item[key], str) for key in REQUIRED_EVIDENCE_KEYS):
            raise AgentOutputValidationError(f"evidence[{index}] values must be strings")
        if item["severity"] not in ALLOWED_EVIDENCE_SEVERITIES:
            raise AgentOutputValidationError(f"evidence[{index}] has invalid severity")
        if any(not item[key].strip() for key in REQUIRED_EVIDENCE_KEYS):
            raise AgentOutputValidationError(f"evidence[{index}] values must be non-empty")

    recommendation = value["recommendation"]
    if not isinstance(recommendation, str) or not recommendation.strip():
        raise AgentOutputValidationError("recommendation must be a non-empty string")
