from enum import Enum
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, conint, validator


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    UNKNOWN = "unknown"


RiskScore = conint(strict=True, ge=0, le=100)


class StrictModel(BaseModel):
    class Config:
        extra = "forbid"
        use_enum_values = True


class AnalyzeUrlRequest(StrictModel):
    url: str
    source: Literal["manual_input"] = "manual_input"


class AgentResult(StrictModel):
    input_url: str
    final_url: Optional[str]
    binary_prediction: Optional[Literal[0, 1]]
    risk_level: RiskLevel
    risk_score: RiskScore
    summary: str
    evidence: List[Dict[str, Any]]
    recommendation: str

    @validator("binary_prediction", pre=True)
    def reject_boolean_prediction(cls, value: object) -> object:
        if isinstance(value, bool):
            raise ValueError("binary_prediction must be 0, 1, or null")
        return value


class AnalyzeSuccessResponse(AgentResult):
    success: Literal[True] = True
    analysis_id: str


class ErrorDetail(StrictModel):
    code: str
    message: str
    retryable: bool


class ErrorResponse(StrictModel):
    success: Literal[False] = False
    error: ErrorDetail


class HealthResponse(StrictModel):
    status: Literal["ok"] = "ok"
    agent_mode: Literal["mock", "real"]

