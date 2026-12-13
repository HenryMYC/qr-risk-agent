"""Bounded orchestration and stable public API for URL risk analysis."""

from __future__ import annotations

from dataclasses import dataclass, replace
from threading import Lock
from time import perf_counter
from typing import Mapping, Optional, Protocol, Sequence, Tuple

from .deepseek import DeepSeekDecision, InspectableTool
from .models import AgentResult, EvidenceItem, RiskLevel
from .tools import (
    InvalidAgentInput,
    ReputationProvider,
    ReputationTool,
    ReputationVerdict,
    SandboxPageTool,
    SandboxProvider,
    ToolObservation,
    URLContext,
    URLFeatureTool,
    VirusTotalURLProvider,
    VirusTotalURLTool,
)

_BASE_RISK_SCORE = 8
_UNKNOWN_RISK_SCORE = 50


@dataclass(frozen=True)
class URLAnalysisTrace:
    """Internal URL result plus executed-tool observations for V2 adaptation."""

    result: dict
    observations: Tuple[ToolObservation, ...]
    available_tools: Tuple[str, ...]


class Orchestrator(Protocol):
    def investigate(
        self,
        context: URLContext,
        tools: Mapping[str, InspectableTool],
        *,
        max_tool_calls: int,
        require_sandbox: bool,
    ) -> Tuple[DeepSeekDecision, Tuple[ToolObservation, ...]]:
        ...


class URLRiskAgent:
    """Tool-assisted Agent with deterministic output and safety guardrails."""

    def __init__(
        self,
        reputation_provider: Optional[ReputationProvider] = None,
        virustotal_provider: Optional[VirusTotalURLProvider] = None,
        sandbox_provider: Optional[SandboxProvider] = None,
        orchestrator: Optional[Orchestrator] = None,
        *,
        max_tool_calls: int = 4,
        require_sandbox: bool = True,
        virustotal_min_harmless: int = 10,
        virustotal_malicious_threshold: int = 2,
        virustotal_max_age_days: int = 90,
    ) -> None:
        if max_tool_calls < 1:
            raise ValueError("max_tool_calls must be at least 1")
        if require_sandbox and sandbox_provider is not None and max_tool_calls < 2:
            raise ValueError(
                "max_tool_calls must be at least 2 when sandbox inspection is required"
            )
        tools: dict[str, InspectableTool] = {}
        feature_tool = URLFeatureTool()
        tools[feature_tool.name] = feature_tool
        if reputation_provider is not None:
            reputation_tool = ReputationTool(reputation_provider)
            tools[reputation_tool.name] = reputation_tool
        if virustotal_provider is not None:
            virustotal_tool = VirusTotalURLTool(
                virustotal_provider,
                min_harmless=virustotal_min_harmless,
                malicious_threshold=virustotal_malicious_threshold,
                max_age_days=virustotal_max_age_days,
            )
            tools[virustotal_tool.name] = virustotal_tool
        if sandbox_provider is not None:
            sandbox_tool = SandboxPageTool(sandbox_provider)
            tools[sandbox_tool.name] = sandbox_tool
        self._tools = tools
        self._orchestrator = orchestrator
        self._max_tool_calls = max_tool_calls
        self._require_sandbox = require_sandbox and sandbox_provider is not None

    def analyze_url(self, url: str) -> dict:
        """Return the frozen eight-field backend result."""

        return self.analyze_url_with_trace(url).result

    def analyze_url_with_trace(self, url: str) -> URLAnalysisTrace:
        """Return the legacy result and internal observations without changing it."""

        available_tools = tuple(self._tools)

        try:
            context = URLContext.from_url(url)
        except (InvalidAgentInput, TypeError, ValueError):
            result = self._unknown_result(
                input_url=url if isinstance(url, str) else "",
                final_url=None,
                evidence=(
                    EvidenceItem(
                        "agent",
                        "invalid_agent_input",
                        "unknown",
                        "The Agent did not receive a valid normalised HTTP or HTTPS URL.",
                    ),
                ),
            ).to_dict()
            return URLAnalysisTrace(result, (), available_tools)

        if self._orchestrator is not None:
            try:
                decision, observations = self._orchestrator.investigate(
                    context,
                    self._tools,
                    max_tool_calls=self._max_tool_calls,
                    require_sandbox=self._require_sandbox,
                )
                result = self._finalize_llm_decision(
                    context, decision, observations
                ).to_dict()
                return URLAnalysisTrace(result, observations, available_tools)
            except Exception:
                observations = self._run_fallback_tools(context)
                observations += (
                    ToolObservation(
                        source="deepseek",
                        status="error",
                        score_delta=0,
                        evidence=(
                            EvidenceItem(
                                "deepseek",
                                "deepseek_unavailable",
                                "unknown",
                                "The AI orchestration service was unavailable, so a guarded fallback assessment was used.",
                            ),
                        ),
                    ),
                )
                result = self._fallback_decide(context, observations).to_dict()
                return URLAnalysisTrace(result, observations, available_tools)

        observations = self._run_fallback_tools(context)
        result = self._fallback_decide(context, observations).to_dict()
        return URLAnalysisTrace(result, observations, available_tools)

    def _run_fallback_tools(self, context: URLContext) -> Tuple[ToolObservation, ...]:
        observations = []
        for name in (
            "inspect_url_structure",
            "lookup_url_reputation",
            "lookup_virustotal_url",
            "inspect_page_in_sandbox",
        ):
            tool = self._tools.get(name)
            if tool is not None:
                observations.append(self._run_tool(name, tool, context))
        return tuple(observations)

    @staticmethod
    def _run_tool(
        name: str, tool: InspectableTool, context: URLContext
    ) -> ToolObservation:
        started = perf_counter()
        try:
            observation = tool.inspect(context)
            return replace(
                observation,
                duration_ms=max(0, round((perf_counter() - started) * 1000)),
            )
        except TimeoutError:
            return ToolObservation(
                name,
                "timeout",
                0,
                (
                    EvidenceItem(
                        name,
                        "tool_timeout",
                        "unknown",
                        "An approved evidence tool timed out.",
                    ),
                ),
                duration_ms=max(0, round((perf_counter() - started) * 1000)),
            )
        except Exception:
            return ToolObservation(
                name,
                "error",
                0,
                (
                    EvidenceItem(
                        name,
                        "tool_unavailable",
                        "unknown",
                        "An approved evidence tool was unavailable.",
                    ),
                ),
                duration_ms=max(0, round((perf_counter() - started) * 1000)),
            )

    def _finalize_llm_decision(
        self,
        context: URLContext,
        decision: DeepSeekDecision,
        observations: Sequence[ToolObservation],
    ) -> AgentResult:
        evidence = tuple(item for obs in observations for item in obs.evidence)
        evidence += decision.semantic_evidence
        level = decision.risk_level
        score = _clamp_score(decision.risk_score)
        confirmed_malicious = _confirmed_malicious(observations)
        sandbox_ok = _sandbox_succeeded(observations)
        high_evidence = [item for item in evidence if item.severity == "high"]
        medium_evidence = [item for item in evidence if item.severity == "medium"]
        successful_tools = [obs for obs in observations if obs.status == "ok"]
        degraded = _critical_evidence_degraded(observations, sandbox_ok)

        if confirmed_malicious:
            level, score = RiskLevel.HIGH, max(score, 85)
        elif self._require_sandbox and not sandbox_ok:
            level, score = RiskLevel.UNKNOWN, _UNKNOWN_RISK_SCORE
        elif not successful_tools:
            level, score = RiskLevel.UNKNOWN, _UNKNOWN_RISK_SCORE
        elif degraded and not high_evidence:
            level, score = RiskLevel.UNKNOWN, _UNKNOWN_RISK_SCORE
        elif level is RiskLevel.HIGH and not high_evidence:
            level, score = RiskLevel.UNKNOWN, _UNKNOWN_RISK_SCORE
        elif level is RiskLevel.LOW and high_evidence:
            level, score = RiskLevel.MEDIUM, max(score, 45)
        elif level is RiskLevel.LOW and medium_evidence:
            level, score = RiskLevel.MEDIUM, max(score, 30)

        score = _align_score(level, score)
        prediction = (
            1 if level is RiskLevel.HIGH else 0 if level is RiskLevel.LOW else None
        )
        # Return DeepSeek's human-readable rationale only when its proposed decision
        # survived every deterministic guardrail and it cited real tool evidence.
        # Otherwise use the trusted deterministic explanation so the public summary
        # can never contradict the final score or rating.
        summary = _validated_llm_summary(
            decision=decision,
            final_level=level,
            final_score=score,
            evidence=evidence,
        )
        return AgentResult(
            input_url=context.original_url,
            final_url=_final_url_from_observations(context.original_url, observations),
            binary_prediction=prediction,
            risk_level=level,
            risk_score=score,
            summary=summary,
            evidence=evidence,
            recommendation=_recommendation_for(level),
        )

    def _fallback_decide(
        self,
        context: URLContext,
        observations: Sequence[ToolObservation],
    ) -> AgentResult:
        evidence = tuple(item for obs in observations for item in obs.evidence)
        score = _clamp_score(
            _BASE_RISK_SCORE + sum(obs.score_delta for obs in observations)
        )
        malicious = _confirmed_malicious(observations)
        sandbox_ok = _sandbox_succeeded(observations)
        successful_tools = [obs for obs in observations if obs.status == "ok"]
        degraded = _critical_evidence_degraded(observations, sandbox_ok)

        if malicious:
            level = RiskLevel.HIGH
            score = max(score, 85)
        elif self._require_sandbox and not sandbox_ok:
            level, score = RiskLevel.UNKNOWN, _UNKNOWN_RISK_SCORE
        elif not successful_tools:
            level, score = RiskLevel.UNKNOWN, _UNKNOWN_RISK_SCORE
        elif degraded and score < 70:
            level, score = RiskLevel.UNKNOWN, _UNKNOWN_RISK_SCORE
        else:
            level = _risk_level_for_score(score)
        score = _align_score(level, score)
        prediction = (
            1 if level is RiskLevel.HIGH else 0 if level is RiskLevel.LOW else None
        )
        return AgentResult(
            input_url=context.original_url,
            final_url=_final_url_from_observations(context.original_url, observations),
            binary_prediction=prediction,
            risk_level=level,
            risk_score=score,
            summary=_summary_for(level, evidence),
            evidence=evidence,
            recommendation=_recommendation_for(level),
        )

    @staticmethod
    def _unknown_result(
        input_url: str,
        final_url: Optional[str],
        evidence: Sequence[EvidenceItem],
    ) -> AgentResult:
        return AgentResult(
            input_url=input_url,
            final_url=final_url,
            binary_prediction=None,
            risk_level=RiskLevel.UNKNOWN,
            risk_score=_UNKNOWN_RISK_SCORE,
            summary="The available evidence was insufficient to assess this URL reliably.",
            evidence=tuple(evidence),
            recommendation=(
                "Do not treat this result as safe. Verify the URL through an official "
                "channel or try the analysis again later."
            ),
        )


def _confirmed_malicious(observations: Sequence[ToolObservation]) -> bool:
    return any(
        observation.verdict is ReputationVerdict.MALICIOUS
        or (
            observation.source == "lookup_url_reputation"
            and any(
                item.code == "confirmed_malicious" for item in observation.evidence
            )
        )
        for observation in observations
    )


def _sandbox_succeeded(observations: Sequence[ToolObservation]) -> bool:
    return any(
        observation.source == "inspect_page_in_sandbox"
        and observation.status == "ok"
        for observation in observations
    )


def _critical_evidence_degraded(
    observations: Sequence[ToolObservation], sandbox_ok: bool
) -> bool:
    reputation_sources = {"lookup_url_reputation", "lookup_virustotal_url"}
    reputation_resolved = any(
        observation.source in reputation_sources
        and (
            observation.verdict in {
                ReputationVerdict.BENIGN,
                ReputationVerdict.MALICIOUS,
            }
            or (
                observation.status == "ok"
                and any(
                    item.severity in {"medium", "high"}
                    for item in observation.evidence
                )
            )
        )
        for observation in observations
    )
    for observation in observations:
        if observation.status in {"timeout", "error"}:
            return True
        if (
            observation.source == "inspect_page_in_sandbox"
            and observation.status != "ok"
        ):
            return True
        if (
            observation.source in reputation_sources
            and observation.status == "unknown"
            and not sandbox_ok
            and not reputation_resolved
        ):
            return True
    return False


def _final_url_from_observations(
    default: str, observations: Sequence[ToolObservation]
) -> str:
    for observation in reversed(observations):
        value = observation.details.get("final_url")
        if isinstance(value, str) and value:
            return value
    return default


def _clamp_score(score: int) -> int:
    return max(0, min(100, int(score)))


def _align_score(level: RiskLevel, score: int) -> int:
    if level is RiskLevel.UNKNOWN:
        return _UNKNOWN_RISK_SCORE
    if level is RiskLevel.HIGH:
        return max(70, score)
    if level is RiskLevel.MEDIUM:
        return min(69, max(30, score))
    return min(29, score)


def _risk_level_for_score(score: int) -> RiskLevel:
    if score >= 70:
        return RiskLevel.HIGH
    if score >= 30:
        return RiskLevel.MEDIUM
    return RiskLevel.LOW


def _summary_for(level: RiskLevel, evidence: Sequence[EvidenceItem]) -> str:
    material = [
        item.description for item in evidence if item.severity in {"medium", "high"}
    ][:2]
    detail = " ".join(material)
    if level is RiskLevel.HIGH:
        return (
            "The URL has strong evidence of risk. " + detail
            if detail
            else "The URL has strong evidence associated with malicious activity."
        )
    if level is RiskLevel.MEDIUM:
        return (
            "The URL has suspicious characteristics that require caution. " + detail
            if detail
            else "The URL has suspicious characteristics that require caution."
        )
    if level is RiskLevel.UNKNOWN:
        return (
            "The available live evidence was insufficient or degraded, so the URL "
            "could not be assessed reliably."
        )
    return (
        "No strong suspicious indicators were observed in the completed checks; "
        "this does not guarantee the destination is safe."
    )


def _validated_llm_summary(
    *,
    decision: DeepSeekDecision,
    final_level: RiskLevel,
    final_score: int,
    evidence: Sequence[EvidenceItem],
) -> str:
    """Expose a grounded DeepSeek explanation without weakening final guardrails."""

    if decision.risk_level is not final_level or decision.risk_score != final_score:
        return _summary_for(final_level, evidence)

    available_codes = {item.code for item in evidence}
    cited_codes = set(decision.supporting_evidence_codes)
    if available_codes and not cited_codes:
        return _summary_for(final_level, evidence)
    if not cited_codes.issubset(available_codes):
        return _summary_for(final_level, evidence)

    explanation = " ".join(decision.summary.split()).strip()[:600]
    if not explanation:
        return _summary_for(final_level, evidence)
    return (
        f"DeepSeek assessed this URL as {final_level.value} risk with a score of "
        f"{final_score}/100. {explanation}"
    )


def _recommendation_for(level: RiskLevel) -> str:
    if level is RiskLevel.HIGH:
        return (
            "Do not open the link or enter personal information. Verify the destination "
            "through an official channel."
        )
    if level is RiskLevel.MEDIUM:
        return (
            "Proceed only if you expected the link, and independently verify the domain "
            "before entering sensitive information."
        )
    if level is RiskLevel.UNKNOWN:
        return (
            "Do not treat this result as safe. Verify the link independently or repeat "
            "the analysis later."
        )
    return (
        "The completed checks found no strong indicators, but you should still verify "
        "the destination before entering sensitive information."
    )


_DEFAULT_AGENT: Optional[URLRiskAgent] = None
_DEFAULT_AGENT_BUILD_FAILED = False
_DEFAULT_AGENT_LOCK = Lock()


def _load_default_agent() -> Optional[URLRiskAgent]:
    global _DEFAULT_AGENT, _DEFAULT_AGENT_BUILD_FAILED
    if _DEFAULT_AGENT is None and not _DEFAULT_AGENT_BUILD_FAILED:
        with _DEFAULT_AGENT_LOCK:
            if _DEFAULT_AGENT is None and not _DEFAULT_AGENT_BUILD_FAILED:
                try:
                    from .factory import build_agent_from_env

                    _DEFAULT_AGENT = build_agent_from_env()
                except Exception:
                    _DEFAULT_AGENT_BUILD_FAILED = True
    return _DEFAULT_AGENT


def analyze_url_with_trace(url: str) -> URLAnalysisTrace:
    """Internal V2 adapter entry point that preserves the legacy result object."""

    default_agent = _load_default_agent()
    if default_agent is not None:
        return default_agent.analyze_url_with_trace(url)

    try:
        context = URLContext.from_url(url)
        final_url: Optional[str] = context.original_url
        input_url = context.original_url
        evidence_code = "agent_configuration_unavailable"
        description = (
            "The configured Agent integrations could not be initialised, so no risk "
            "assessment was attempted."
        )
    except (InvalidAgentInput, TypeError, ValueError):
        final_url = None
        input_url = url if isinstance(url, str) else ""
        evidence_code = "invalid_agent_input"
        description = (
            "The Agent did not receive a valid normalised HTTP or HTTPS URL."
        )
    result = URLRiskAgent._unknown_result(
        input_url=input_url,
        final_url=final_url,
        evidence=(EvidenceItem("agent", evidence_code, "unknown", description),),
    ).to_dict()
    observation = ToolObservation(
        source="agent_configuration",
        status="error",
        score_delta=0,
        evidence=(EvidenceItem("agent", evidence_code, "unknown", description),),
    )
    return URLAnalysisTrace(result, (observation,), ())


def analyze_url(url: str) -> dict:
    """Stable function used by the FastAPI ``AgentService`` adapter."""

    return analyze_url_with_trace(url).result
