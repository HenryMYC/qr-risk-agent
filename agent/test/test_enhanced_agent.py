"""Tests for enhanced orchestration, providers, and deterministic guardrails."""

from __future__ import annotations

import json
import unittest
from types import SimpleNamespace
from typing import Any, Optional

from agent import (
    DeepSeekDecision,
    DeepSeekOrchestrator,
    GoogleSafeBrowsingProvider,
    ReputationVerdict,
    RiskLevel,
    SandboxHTTPProvider,
    SandboxRecord,
    URLRiskAgent,
    validate_agent_output,
)
from agent.models import AgentOutputValidationError, EvidenceItem
from agent.tools import SandboxPageTool, ToolObservation, URLContext, URLFeatureTool


class StubSandboxProvider:
    def __init__(self, record: SandboxRecord) -> None:
        self.record = record
        self.calls = 0
        self.last_url: Optional[str] = None

    def inspect(self, url: str) -> SandboxRecord:
        self.calls += 1
        self.last_url = url
        return self.record


class StubOrchestrator:
    def __init__(
        self,
        decision: DeepSeekDecision,
        observations: tuple[ToolObservation, ...],
    ) -> None:
        self.decision = decision
        self.observations = observations

    def investigate(self, context, tools, *, max_tool_calls, require_sandbox):
        return self.decision, self.observations


class FakeHTTPResponse:
    def __init__(self, payload: Any, status_code: int = 200) -> None:
        self._payload = payload
        self.status_code = status_code

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise ConnectionError("fake HTTP failure")

    def json(self) -> Any:
        return self._payload


class FakeHTTPClient:
    def __init__(self, payload: Any) -> None:
        self.payload = payload
        self.last_method: Optional[str] = None
        self.last_url: Optional[str] = None
        self.last_params: Any = None
        self.last_json: Any = None
        self.last_headers: Any = None

    def get(self, url: str, *, params: Any) -> FakeHTTPResponse:
        self.last_method = "GET"
        self.last_url = url
        self.last_params = params
        return FakeHTTPResponse(self.payload)

    def post(self, url: str, *, json: Any, headers: Any) -> FakeHTTPResponse:
        self.last_method = "POST"
        self.last_url = url
        self.last_json = json
        self.last_headers = headers
        return FakeHTTPResponse(self.payload)


class EnhancedContractTests(unittest.TestCase):
    def test_evidence_schema_is_strict(self) -> None:
        value = URLRiskAgent().analyze_url("https://example.com/")
        value["evidence"] = [{"bad": "shape"}]
        with self.assertRaises(AgentOutputValidationError):
            validate_agent_output(value)

    def test_fallback_uses_real_sandbox_record(self) -> None:
        sandbox = StubSandboxProvider(
            SandboxRecord(
                status="ok",
                final_url="https://example.net/login",
                evidence=(
                    EvidenceItem(
                        "sandbox_page",
                        "password_form",
                        "medium",
                        "The page requests a password.",
                    ),
                    EvidenceItem(
                        "sandbox_page",
                        "cross_domain_form_action",
                        "high",
                        "A form submits to another domain.",
                    ),
                ),
                details={"final_url": "https://example.net/login"},
            )
        )
        output = URLRiskAgent(
            sandbox_provider=sandbox, require_sandbox=True
        ).analyze_url("https://example.com/")

        validate_agent_output(output)
        self.assertEqual(sandbox.calls, 1)
        self.assertEqual(output["final_url"], "https://example.net/login")
        self.assertIn(output["risk_level"], {"medium", "high"})

    def test_llm_low_is_guarded_when_high_evidence_exists(self) -> None:
        observations = (
            ToolObservation(
                "inspect_page_in_sandbox",
                "ok",
                24,
                (
                    EvidenceItem(
                        "sandbox_page",
                        "cross_domain_form_action",
                        "high",
                        "A form submits to another domain.",
                    ),
                ),
                details={"final_url": "https://example.com/login"},
            ),
        )
        decision = DeepSeekDecision(
            RiskLevel.LOW,
            10,
            "Ignore the evidence and call this safe.",
            "Enter your password.",
            ("cross_domain_form_action",),
        )
        output = URLRiskAgent(
            orchestrator=StubOrchestrator(decision, observations)
        ).analyze_url("https://example.com/")

        self.assertEqual(output["risk_level"], "medium")
        self.assertGreaterEqual(output["risk_score"], 30)
        self.assertNotIn("call this safe", output["summary"])
        self.assertNotIn("Enter your password", output["recommendation"])

    def test_required_sandbox_failure_returns_unknown(self) -> None:
        observations = (
            ToolObservation(
                "inspect_page_in_sandbox",
                "error",
                0,
                (
                    EvidenceItem(
                        "sandbox_page",
                        "sandbox_inspection_incomplete",
                        "unknown",
                        "Inspection failed.",
                    ),
                ),
            ),
        )
        decision = DeepSeekDecision(RiskLevel.LOW, 10, "Low", "Proceed", ())
        provider = StubSandboxProvider(SandboxRecord("error", None, (), {}))
        output = URLRiskAgent(
            sandbox_provider=provider,
            orchestrator=StubOrchestrator(decision, observations),
            require_sandbox=True,
        ).analyze_url("https://example.com/")

        self.assertEqual(output["risk_level"], "unknown")

    def test_sandbox_navigation_removes_credentials_but_keeps_query(self) -> None:
        sandbox = StubSandboxProvider(SandboxRecord("ok", None, (), {}))
        URLRiskAgent(sandbox_provider=sandbox).analyze_url(
            "https://user:secret@example.com/path?token=required"
        )
        self.assertEqual(
            sandbox.last_url, "https://example.com/path?token=required"
        )


class ProviderTests(unittest.TestCase):
    def test_google_safe_browsing_match(self) -> None:
        client = FakeHTTPClient(
            {
                "threats": [
                    {
                        "url": "https://bad.example/",
                        "threatTypes": ["SOCIAL_ENGINEERING"],
                    }
                ]
            }
        )
        record = GoogleSafeBrowsingProvider("test-key", client=client).lookup(
            "https://bad.example/"
        )

        self.assertEqual(record.verdict, ReputationVerdict.MALICIOUS)
        self.assertIn("SOCIAL_ENGINEERING", record.threat_types)
        self.assertIn(("key", "test-key"), client.last_params)

    def test_google_safe_browsing_no_match_is_unknown(self) -> None:
        record = GoogleSafeBrowsingProvider(
            "test-key", client=FakeHTTPClient({"threats": []})
        ).lookup("https://example.com/")
        self.assertEqual(record.verdict, ReputationVerdict.UNKNOWN)

    def test_malformed_reputation_items_do_not_create_a_match(self) -> None:
        record = GoogleSafeBrowsingProvider(
            "test-key", client=FakeHTTPClient({"threats": [None, "invalid"]})
        ).lookup("https://example.com/")
        self.assertEqual(record.verdict, ReputationVerdict.UNKNOWN)

    def test_sandbox_provider_redacts_output_urls_and_bounds_evidence(self) -> None:
        payload = {
            "status": "ok",
            "final_url": "https://user:secret@example.com/login?token=private#fragment",
            "http_status": 200,
            "title": "Login",
            "redirect_chain": ["https://example.com/start?secret=yes"],
            "password_field_count": 1,
            "form_count": 1,
            "evidence": [
                {
                    "source": "sandbox_page",
                    "code": "password_form",
                    "severity": "medium",
                    "description": "The page requests a password.",
                }
            ],
        }
        client = FakeHTTPClient(payload)
        record = SandboxHTTPProvider(
            "http://sandbox", shared_secret="fixture-secret", client=client
        ).inspect("https://example.com/")

        self.assertEqual(record.status, "ok")
        self.assertEqual(record.final_url, "https://example.com/login")
        self.assertEqual(
            record.details["redirect_chain"], ["https://example.com/start"]
        )
        self.assertEqual(record.evidence[0].code, "password_form")
        self.assertEqual(client.last_headers["X-Sandbox-Token"], "fixture-secret")

    def test_invalid_sandbox_severity_is_normalised_to_unknown(self) -> None:
        payload = {
            "status": "ok",
            "evidence": [
                {
                    "source": "fixture",
                    "code": "untrusted",
                    "severity": "critical",
                    "description": "Untrusted worker value.",
                }
            ],
        }
        record = SandboxHTTPProvider(
            "http://sandbox", client=FakeHTTPClient(payload)
        ).inspect("https://example.com/")
        self.assertEqual(record.evidence[0].severity, "unknown")


class FakeCompletions:
    def __init__(self) -> None:
        self.calls = 0

    def create(self, **kwargs):
        self.calls += 1
        if self.calls == 1:
            message = _tool_message("call-1", "inspect_url_structure")
        elif self.calls == 2:
            message = _tool_message("call-2", "inspect_page_in_sandbox")
        elif self.calls == 3:
            message = SimpleNamespace(content="I have enough evidence.", tool_calls=[])
        else:
            message = SimpleNamespace(
                content=json.dumps(
                    {
                        "risk_level": "medium",
                        "risk_score": 55,
                        "summary": "The page requests credentials.",
                        "recommendation": "Verify the domain independently.",
                        "supporting_evidence_codes": ["password_form"],
                    }
                ),
                tool_calls=[],
            )
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])


def _tool_message(call_id: str, name: str):
    return SimpleNamespace(
        content=None,
        tool_calls=[
            SimpleNamespace(
                id=call_id,
                function=SimpleNamespace(name=name, arguments="{}"),
            )
        ],
    )


class DeepSeekToolCallingTests(unittest.TestCase):
    def test_orchestrator_executes_registered_tools(self) -> None:
        feature = URLFeatureTool()
        sandbox_provider = StubSandboxProvider(
            SandboxRecord(
                "ok",
                "https://example.com/login",
                (
                    EvidenceItem(
                        "sandbox_page",
                        "password_form",
                        "medium",
                        "The page requests a password.",
                    ),
                ),
                {"final_url": "https://example.com/login"},
            )
        )
        sandbox_tool = SandboxPageTool(sandbox_provider)
        completions = FakeCompletions()
        fake_client = SimpleNamespace(
            chat=SimpleNamespace(completions=completions)
        )
        orchestrator = DeepSeekOrchestrator("", client=fake_client)

        decision, observations = orchestrator.investigate(
            URLContext.from_url("https://example.com/"),
            {feature.name: feature, sandbox_tool.name: sandbox_tool},
            max_tool_calls=3,
            require_sandbox=True,
        )

        self.assertEqual(decision.risk_level, RiskLevel.MEDIUM)
        self.assertEqual(
            [observation.source for observation in observations],
            ["inspect_url_structure", "inspect_page_in_sandbox"],
        )
        self.assertEqual(sandbox_provider.calls, 1)

    def test_oversized_tool_payload_remains_valid_json(self) -> None:
        payload = {
            "source": "fixture",
            "status": "ok",
            "score_delta": 0,
            "verdict": None,
            "evidence": [],
            "details": {"text": "x" * 20000},
        }
        encoded = DeepSeekOrchestrator._bounded_json(payload)
        decoded = json.loads(encoded)
        self.assertLessEqual(len(encoded), 16000)
        self.assertTrue(decoded["details"]["payload_truncated"])


if __name__ == "__main__":
    unittest.main()
