"""Strict Backend-owned models for the Iteration 2 public contract.

The legacy models in ``app.schemas`` remain in place for the Iteration 1
URL-only compatibility endpoint.  These models describe only the new
multi-type QR response and do not contain Agent implementation details.
"""

from enum import Enum
from typing import List, Literal, Optional, Union
from uuid import UUID

from pydantic import BaseModel, Field, StrictBool, StrictStr, conint, root_validator, validator

from app.schemas import RiskLevel


class ContractModel(BaseModel):
    """Pydantic v1 base model with the frozen strict-object behaviour."""

    class Config:
        extra = "forbid"
        use_enum_values = True

        @staticmethod
        def schema_extra(schema, model):
            # Pydantic 1 omits null from Optional[T]. OpenAPI 3.1 must retain
            # the distinction between a required null and a missing property.
            # The selected variant forbids unknown keys. On the root union
            # an empty property list plus additionalProperties=false rejects all keys.
            if "oneOf" in schema:
                schema.pop("additionalProperties", None)
            properties = schema.get("properties", {})
            for field in model.__fields__.values():
                if field.allow_none and field.alias in properties:
                    properties[field.alias] = {
                        "anyOf": [properties[field.alias], {"type": "null"}]
                    }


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


class WebUrlDetails(ContractModel):
    normalized_url: StrictStr
    final_url: Optional[StrictStr] = Field(...)


class PaymentDetails(ContractModel):
    action: Literal["payment"]
    payment_kind: Optional[StrictStr] = Field(...)


class WechatContactCardDetails(ContractModel):
    action: Literal["add_contact"]


class AppDeepLinkDetails(ContractModel):
    host: Optional[StrictStr] = Field(...)
    path: Optional[StrictStr] = Field(...)
    action_hint: Optional[StrictStr] = Field(...)


class PlainTextDetails(ContractModel):
    text_length: NonNegativeInt


class WifiDetails(ContractModel):
    ssid: Optional[StrictStr] = Field(...)
    security: Optional[StrictStr] = Field(...)
    hidden: Optional[StrictBool] = Field(...)
    password_present: StrictBool


class UnknownDetails(ContractModel):
    length: NonNegativeInt
    structure_hint: Optional[StrictStr] = Field(...)


class PublicPayload(ContractModel):
    platform: Optional[StrictStr] = Field(...)
    scheme: Optional[StrictStr] = Field(...)
    display_content: StrictStr
    classification_confidence: ClassificationConfidence


class WebUrlPayload(PublicPayload):
    payload_type: Literal["web_url"]
    details: WebUrlDetails


class PaymentPayload(PublicPayload):
    payload_type: Literal["payment"]
    details: PaymentDetails


class WechatContactCardPayload(PublicPayload):
    payload_type: Literal["wechat_contact_card"]
    details: WechatContactCardDetails


class AppDeepLinkPayload(PublicPayload):
    payload_type: Literal["app_deep_link"]
    details: AppDeepLinkDetails


class PlainTextPayload(PublicPayload):
    payload_type: Literal["plain_text"]
    details: PlainTextDetails


class WifiPayload(PublicPayload):
    payload_type: Literal["wifi"]
    details: WifiDetails


class UnknownPayload(PublicPayload):
    payload_type: Literal["unknown"]
    details: UnknownDetails


class PayloadView(ContractModel):
    """The discriminator selects exactly one public allow-list before parsing."""

    __root__: Union[
        WebUrlPayload, PaymentPayload, WechatContactCardPayload,
        AppDeepLinkPayload, PlainTextPayload, WifiPayload, UnknownPayload,
    ] = Field(..., discriminator="payload_type")

    @property
    def payload_type(self) -> str:
        return self.__root__.payload_type


class ImageContext(ContractModel):
    ocr_text: StrictStr
    extraction_status: ExtractionStatus
    source: ImageContextSource


class ContextAssessment(ContractModel):
    status: ContextAssessmentStatus
    image_claim: Optional[StrictStr] = Field(...)
    decoded_action: StrictStr
    reason: Optional[StrictStr] = Field(...)


class EvidenceItem(ContractModel):
    source: StrictStr
    code: StrictStr
    severity: EvidenceSeverity
    description: StrictStr


class Assessment(ContractModel):
    risk_level: RiskLevel
    risk_score: Optional[StrictScore] = Field(...)
    binary_prediction: Optional[Literal[0, 1]] = Field(...)
    summary: StrictStr
    recommendation: StrictStr
    context_assessment: ContextAssessment
    evidence: List[EvidenceItem]

    @validator("binary_prediction", pre=True)
    def reject_boolean_prediction(cls, value: object) -> object:
        if value is not None and type(value) is not int:
            raise ValueError("binary_prediction must be 0, 1, or null")
        return value


class ToolRun(ContractModel):
    tool_name: StrictStr
    status: ToolRunStatus
    duration_ms: NonNegativeInt
    evidence_count: NonNegativeInt
    error_code: Optional[StrictStr] = Field(...)


class AnalysisMeta(ContractModel):
    cache_hit: StrictBool
    cache_scope: CacheScope
    total_duration_ms: NonNegativeInt
    analysis_version: StrictStr


class AgentResultV2(ContractModel):
    """Frozen Backend↔Agent result boundary for one QR analysis."""

    assessment: Assessment
    tool_runs: List[ToolRun]


class ResponseEnvelope(ContractModel):
    @validator("success", pre=True, check_fields=False)
    def strict_success(cls, value):
        if type(value) is not bool:
            raise ValueError("success must be boolean")
        return value


class AnalysisResponseV2(ResponseEnvelope):
    success: Literal[True]
    analysis_id: StrictStr
    payload: PayloadView
    image_context: ImageContext
    assessment: Assessment
    tool_runs: List[ToolRun]
    meta: AnalysisMeta

    @root_validator(skip_on_failure=True)
    def web_only_prediction(cls, values):
        if (values["payload"].payload_type != PayloadType.WEB_URL
                and values["assessment"].binary_prediction is not None):
            raise ValueError("binary_prediction is reserved for Web URLs")
        return values

    @validator("analysis_id")
    def validate_uuid(cls, value: str) -> str:
        try:
            return str(UUID(value))
        except (TypeError, ValueError) as exc:
            raise ValueError("analysis_id must be a UUID string") from exc


class ErrorDetailV2(ContractModel):
    code: Literal[
        "INVALID_URL", "UNSUPPORTED_FILE_TYPE", "FILE_TOO_LARGE", "QR_NOT_FOUND",
        "AGENT_TIMEOUT", "AGENT_INVALID_OUTPUT", "AGENT_UNAVAILABLE", "INTERNAL_ERROR",
    ]
    message: StrictStr
    retryable: StrictBool


class ErrorResponseV2(ResponseEnvelope):
    success: Literal[False]
    error: ErrorDetailV2
