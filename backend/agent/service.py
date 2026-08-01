"""Bounded orchestration and public API for URL risk analysis."""

from __future__ import annotations

from typing import List, Optional, Sequence

from .models import AgentResult, EvidenceItem, RiskLevel
from .tools import (
    InvalidAgentInput,
    ReputationProvider,
    ReputationTool,
    ReputationVerdict,
    ToolObservation,
    URLContext,
    URLFeatureTool,
)


_BASE_RISK_SCORE = 8
_UNKNOWN_RISK_SCORE = 50


class URLRiskAgent:
    """A deterministic, bounded Agent that reasons over sanitised evidence."""

    def __init__(
        self,
        reputation_provider: Optional[ReputationProvider] = None,
        max_tool_calls: int = 2,
    ) -> None:
        if max_tool_calls < 1:
            raise ValueError("max_tool_calls must be at least 1")
        self._feature_tool = URLFeatureTool()
        self._reputation_tool = (
            ReputationTool(reputation_provider) if reputation_provider is not None else None
        )
        self._max_tool_calls = max_tool_calls

    def analyze_url(self, url: str) -> dict:
        """Return the frozen eight-field Agent result for a normalised URL."""

        try:
            context = URLContext.from_url(url)
        except (InvalidAgentInput, TypeError, ValueError):
            return self._unknown_result(
                input_url=url if isinstance(url, str) else "",
                final_url=None,
                evidence=(
                    EvidenceItem(
                        source="agent",
                        code="invalid_agent_input",
                        severity="unknown",
                        description=(
                            "The Agent did not receive a valid normalised HTTP or HTTPS URL."
                        ),
                    ),
                ),
            ).to_dict()

        observations: List[ToolObservation] = []
        observations.append(self._run_tool(self._feature_tool, context))

        provisional_score = _clamp_score(
            _BASE_RISK_SCORE + sum(item.score_delta for item in observations)
        )
        tool_calls = 1

        # Strong structural evidence is sufficient to stop. Otherwise, use the
        # optional approved reputation source when the bounded budget permits.
        if (
            provisional_score < 70
            and self._reputation_tool is not None
            and tool_calls < self._max_tool_calls
        ):
            observations.append(self._run_tool(self._reputation_tool, context))

        return self._decide(context, observations).to_dict()

    @staticmethod
    def _run_tool(tool: object, context: URLContext) -> ToolObservation:
        source = getattr(tool, "name", "tool")
        try:
            return tool.inspect(context)  # type: ignore[attr-defined]
        except TimeoutError:
            return ToolObservation(
                source=source,
                status="timeout",
                score_delta=0,
                evidence=(
                    EvidenceItem(
                        source=source,
                        code="tool_timeout",
                        severity="unknown",
                        description="An approved evidence tool timed out.",
                    ),
                ),
            )
        except Exception:
            return ToolObservation(
                source=source,
                status="error",
                score_delta=0,
                evidence=(
                    EvidenceItem(
                        source=source,
                        code="tool_unavailable",
                        severity="unknown",
                        description="An approved evidence tool was unavailable.",
                    ),
                ),
            )

    def _decide(
        self,
        context: URLContext,
        observations: Sequence[ToolObservation],
    ) -> AgentResult:
        score = _clamp_score(
            _BASE_RISK_SCORE + sum(observation.score_delta for observation in observations)
        )
        evidence = tuple(
            item for observation in observations for item in observation.evidence
        )
        malicious = any(
            observation.verdict is ReputationVerdict.MALICIOUS
            for observation in observations
        )
        degraded_evidence = any(
            observation.status in {"timeout", "error", "unknown"}
            for observation in observations
        )

        if malicious:
            score = max(score, 85)
            level = RiskLevel.HIGH
        elif degraded_evidence and score < 70:
            return self._unknown_result(
                input_url=context.original_url,
                final_url=context.original_url,
                evidence=evidence,
            )
        else:
            level = _risk_level_for_score(score)

        prediction = 1 if level is RiskLevel.HIGH else 0 if level is RiskLevel.LOW else None
        return AgentResult(
            input_url=context.original_url,
            final_url=context.original_url,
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


def _clamp_score(score: int) -> int:
    return max(0, min(100, int(score)))


def _risk_level_for_score(score: int) -> RiskLevel:
    if score >= 70:
        return RiskLevel.HIGH
    if score >= 30:
        return RiskLevel.MEDIUM
    return RiskLevel.LOW


def _summary_for(level: RiskLevel, evidence: Sequence[EvidenceItem]) -> str:
    material = [
        item.description
        for item in evidence
        if item.severity in {"medium", "high"}
    ][:2]
    if level is RiskLevel.HIGH:
        detail = " ".join(material)
        return (
            "The URL has strong risk indicators. " + detail
            if detail
            else "The URL has strong evidence associated with malicious activity."
        )
    if level is RiskLevel.MEDIUM:
        detail = " ".join(material)
        return (
            "The URL has suspicious characteristics that require caution. " + detail
            if detail
            else "The URL has suspicious characteristics that require caution."
        )
    return (
        "No strong suspicious URL-structure indicators were detected in this limited analysis."
    )


def _recommendation_for(level: RiskLevel) -> str:
    if level is RiskLevel.HIGH:
        return (
            "Do not open the link or enter personal information. Verify the destination "
            "through an official channel."
        )
    if level is RiskLevel.MEDIUM:
        return (
            "Open the link only if you expected it, and verify the domain before entering "
            "sensitive information."
        )
    return (
        "The link appears low risk based on available evidence. Verify the destination "
        "before entering sensitive information."
    )


_DEFAULT_AGENT = URLRiskAgent()


def analyze_url(url: str) -> dict:
    """Stable function used by the FastAPI ``AgentService`` adapter."""

    return _DEFAULT_AGENT.analyze_url(url)
