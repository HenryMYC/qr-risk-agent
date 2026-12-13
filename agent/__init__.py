"""Public interface for the enhanced URL risk analysis Agent."""

from .deepseek import DeepSeekDecision, DeepSeekOrchestrator
from .factory import build_agent_from_env
from .models import AgentOutputValidationError, RiskLevel, validate_agent_output
from .models_v2 import (
    AgentResultV2,
    AgentV2ValidationError,
    Assessment,
    ClassificationConfidence,
    ContextAssessment,
    ContextExtractionStatus,
    ContextSource,
    ContextStatus,
    ImageContext,
    PayloadType,
    QRPayload,
    ToolRun,
    ToolRunStatus,
    validate_agent_result_v2,
)
from .multitype import MultiTypeAgent, analyze_payload
from .providers import (
    GoogleSafeBrowsingProvider,
    SandboxHTTPProvider,
    VirusTotalURLProvider,
)
from .service import URLRiskAgent, analyze_url
from .tools import (
    ReputationProvider,
    ReputationRecord,
    ReputationVerdict,
    SandboxProvider,
    SandboxRecord,
    VirusTotalURLRecord,
)

__all__ = [
    "AgentOutputValidationError",
    "AgentResultV2",
    "AgentV2ValidationError",
    "Assessment",
    "ClassificationConfidence",
    "ContextAssessment",
    "ContextExtractionStatus",
    "ContextSource",
    "ContextStatus",
    "DeepSeekDecision",
    "DeepSeekOrchestrator",
    "GoogleSafeBrowsingProvider",
    "ImageContext",
    "MultiTypeAgent",
    "PayloadType",
    "QRPayload",
    "ReputationProvider",
    "ReputationRecord",
    "ReputationVerdict",
    "RiskLevel",
    "SandboxHTTPProvider",
    "SandboxProvider",
    "SandboxRecord",
    "URLRiskAgent",
    "VirusTotalURLProvider",
    "VirusTotalURLRecord",
    "analyze_url",
    "analyze_payload",
    "build_agent_from_env",
    "ToolRun",
    "ToolRunStatus",
    "validate_agent_output",
    "validate_agent_result_v2",
]
