"""Strict Backend-owned models for the Iteration 2 public contract.

The legacy models in ``app.schemas`` remain in place for the Iteration 1
URL-only compatibility endpoint.  These models describe only the new
multi-type QR response and do not contain Agent implementation details.
"""

from enum import Enum
from typing import Any, Dict, List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, conint, validator


class ContractModel(BaseModel):
    """Pydantic v1 base model with the frozen strict-object behaviour."""

    class Config:
        extra = "forbid"
        use_enum_values = True


class PayloadType(str, Enum):
    WEB_URL = "web_url"
    PAYMENT = "payment"
    WECHAT_CONTACT_CARD = "wechat_contact_card"
    APP_DEEP_LINK = "app_deep_link"
    PLAIN_TEXT = "plain_text"
    WIFI = "wifi"
    UNKNOWN = "unknown"


class ClassificationConfidence(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ExtractionStatus(str, Enum):
    SUCCESS = "success"
    EMPTY = "empty"
    UNAVAILABLE = "unavailable"


class ImageContextSource(str, Enum):
    OCR = "ocr"
    MOCK = "mock"
    NONE = "none"


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    UNKNOWN = "unknown"


class ContextAssessmentStatus(str, Enum):
    MATCH = "match"
    MISMATCH = "mismatch"
    NOT_ASSESSED = "not_assessed"


class EvidenceSeverity(str, Enum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    UNKNOWN = "unknown"


class ToolRunStatus(str, Enum):
    SUCCESS = "success"
    TIMEOUT = "timeout"
    FAILED = "failed"
    SKIPPED = "skipped"
    UNAVAILABLE = "unavailable"


class CacheScope(str, Enum):
    NONE = "none"
    TOOL_OBSERVATION = "tool_observation"
    FINAL_RESULT = "final_result"


StrictScore = conint(strict=True, ge=0, le=100)
NonNegativeInt = conint(strict=True, ge=0)


class PayloadView(ContractModel):
    payload_type: PayloadType
    platform: Optional[str] = Field(...)
    scheme: Optional[str] = Field(...)
    display_content: str
    classification_confidence: ClassificationConfidence
    details: Dict[str, Any] = Field(...)


class ImageContext(ContractModel):
    ocr_text: str
    extraction_status: ExtractionStatus
    source: ImageContextSource


class ContextAssessment(ContractModel):
    status: ContextAssessmentStatus
    image_claim: Optional[str] = Field(...)
    decoded_action: str
    reason: Optional[str] = Field(...)


class EvidenceItem(ContractModel):
    source: str
    code: str
    severity: EvidenceSeverity
    description: str


class Assessment(ContractModel):
    risk_level: RiskLevel
    risk_score: Optional[StrictScore] = Field(...)
    binary_prediction: Optional[Literal[0, 1]] = Field(...)
    summary: str
    recommendation: str
    context_assessment: ContextAssessment
    evidence: List[EvidenceItem]

    @validator("binary_prediction", pre=True)
    def reject_boolean_prediction(cls, value: object) -> object:
        if isinstance(value, bool):
            raise ValueError("binary_prediction must be 0, 1, or null")
        return value


class ToolRun(ContractModel):
    tool_name: str
    status: ToolRunStatus
    duration_ms: NonNegativeInt
    evidence_count: NonNegativeInt
    error_code: Optional[str] = Field(...)


class AnalysisMeta(ContractModel):
    cache_hit: bool
    cache_scope: CacheScope
    total_duration_ms: NonNegativeInt
    analysis_version: str


class AgentResultV2(ContractModel):
    """Frozen Backend↔Agent result boundary for one QR analysis."""

    assessment: Assessment
    tool_runs: List[ToolRun]


class AnalysisResponseV2(ContractModel):
    success: Literal[True] = True
    analysis_id: str
    payload: PayloadView
    image_context: ImageContext
    assessment: Assessment
    tool_runs: List[ToolRun]
    meta: AnalysisMeta

    @validator("analysis_id")
    def validate_uuid(cls, value: str) -> str:
        try:
            return str(UUID(value))
        except (TypeError, ValueError) as exc:
            raise ValueError("analysis_id must be a UUID string") from exc


class ErrorDetailV2(ContractModel):
    code: str
    message: str
    retryable: bool


class ErrorResponseV2(ContractModel):
    success: Literal[False] = False
    error: ErrorDetailV2
