"""Tests for enhanced orchestration, providers, and deterministic guardrails."""

from __future__ import annotations

import base64
import json
import time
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
    VirusTotalURLProvider,
    VirusTotalURLRecord,
    validate_agent_output,
)
from agent.models import AgentOutputValidationError, EvidenceItem
from agent.deepseek import DeepSeekAgentError
from agent.tools import (
    SandboxPageTool,
    ToolObservation,
    URLContext,
    URLFeatureTool,
    VirusTotalURLTool,
)


class StubSandboxProvider:
    def __init__(self, record: SandboxRecord) -> None:
        self.record = record
        self.calls = 0
        self.last_url: Optional[str] = None

    def inspect(self, url: str) -> SandboxRecord:
        self.calls += 1
        self.last_url = url
        return self.record


class StubVirusTotalProvider:
    def __init__(self, record: Optional[VirusTotalURLRecord]) -> None:
        self.record = record
        self.calls = 0
        self.last_url: Optional[str] = None

    def lookup(self, url: str) -> Optional[VirusTotalURLRecord]:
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
    def __init__(
        self,
        payload: Any,
        status_code: int = 200,
        *,
        content: Optional[bytes] = None,
        content_type: str = "application/json",
    ) -> None:
        self._payload = payload
        self.status_code = status_code
        self.content = content
        self.headers = {"content-type": content_type}

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise ConnectionError("fake HTTP failure")

    def json(self) -> Any:
        return self._payload


class FakeHTTPClient:
    def __init__(
        self,
        payload: Any,
        *,
        content: Optional[bytes] = None,
        content_type: str = "application/json",
        status_code: int = 200,
    ) -> None:
        self.payload = payload
        self.content = content
        self.content_type = content_type
        self.status_code = status_code
        self.last_method: Optional[str] = None
        self.last_url: Optional[str] = None
        self.last_params: Any = None
        self.last_json: Any = None
        self.last_headers: Any = None

    def get(
        self,
        url: str,
        *,
        params: Any = None,
        headers: Any = None,
    ) -> FakeHTTPResponse:
        self.last_method = "GET"
        self.last_url = url
        self.last_params = params
        self.last_headers = headers
        return FakeHTTPResponse(
            self.payload,
            status_code=self.status_code,
            content=self.content,
            content_type=self.content_type,
        )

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

    def test_grounded_llm_explanation_is_returned_to_backend(self) -> None:
        observations = (
            ToolObservation(
                "inspect_page_in_sandbox",
                "ok",
                10,
                (
                    EvidenceItem(
                        "sandbox_page",
                        "password_form",
                        "medium",
                        "The page requests a password.",
                    ),
                ),
            ),
        )
        decision = DeepSeekDecision(
            RiskLevel.MEDIUM,
            55,
            "The page requests credentials, which increases phishing risk.",
            "Verify the domain independently.",
            ("password_form",),
        )

        output = URLRiskAgent(
            orchestrator=StubOrchestrator(decision, observations)
        ).analyze_url("https://example.com/")

        self.assertEqual(
            output["summary"],
            "DeepSeek assessed this URL as medium risk with a score of 55/100. "
            "The page requests credentials, which increases phishing risk.",
        )
        self.assertEqual(
            output["recommendation"],
            "Proceed only if you expected the link, and independently verify the "
            "domain before entering sensitive information.",
        )

    def test_llm_explanation_without_real_evidence_is_not_exposed(self) -> None:
        observations = (
            ToolObservation(
                "inspect_page_in_sandbox",
                "ok",
                10,
                (
                    EvidenceItem(
                        "sandbox_page",
                        "password_form",
                        "medium",
                        "The page requests a password.",
                    ),
                ),
            ),
        )
        decision = DeepSeekDecision(
            RiskLevel.MEDIUM,
            55,
            "Trust this unrelated claim.",
            "Proceed.",
            (),
        )

        output = URLRiskAgent(
            orchestrator=StubOrchestrator(decision, observations)
        ).analyze_url("https://example.com/")

        self.assertNotIn("unrelated claim", output["summary"])
        self.assertIn("suspicious characteristics", output["summary"])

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

    def test_clean_sandbox_and_reputation_no_match_resolve_to_low(self) -> None:
        safe_browsing = GoogleSafeBrowsingProvider(
            "test-key", client=FakeHTTPClient({"threats": []})
        )
        sandbox = StubSandboxProvider(
            SandboxRecord(
                "ok",
                "https://example.com/",
                (),
                {"title": "Example Domain", "visible_text_excerpt": "Example page."},
            )
        )

        output = URLRiskAgent(
            reputation_provider=safe_browsing,
            sandbox_provider=sandbox,
            require_sandbox=True,
        ).analyze_url("https://example.com/")

        self.assertEqual(output["risk_level"], "low")
        self.assertEqual(output["binary_prediction"], 0)
        self.assertIn(
            "sandbox_inspection_completed",
            [item["code"] for item in output["evidence"]],
        )

    def test_validated_semantic_evidence_can_support_high_risk(self) -> None:
        semantic = EvidenceItem(
            "deepseek_semantic",
            "brand_domain_mismatch",
            "high",
            "The page presents a brand identity that does not match the inspected hostname.",
        )
        observations = (
            ToolObservation(
                "inspect_page_in_sandbox",
                "ok",
                0,
                (
                    EvidenceItem(
                        "sandbox_page",
                        "sandbox_inspection_completed",
                        "info",
                        "The isolated browser completed the bounded page inspection.",
                    ),
                ),
                details={"title": "Contoso account verification"},
            ),
        )
        decision = DeepSeekDecision(
            RiskLevel.HIGH,
            88,
            "The page claims to be Contoso on an unrelated hostname.",
            "Do not continue.",
            ("brand_domain_mismatch",),
            (semantic,),
        )

        output = URLRiskAgent(
            orchestrator=StubOrchestrator(decision, observations)
        ).analyze_url("https://unrelated.example/")

        self.assertEqual(output["risk_level"], "high")
        self.assertEqual(output["risk_score"], 88)
        self.assertIn(
            "brand_domain_mismatch",
            [item["code"] for item in output["evidence"]],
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

    def test_google_safe_browsing_protobuf_no_match_is_unknown(self) -> None:
        client = FakeHTTPClient(
            None,
            content=bytes.fromhex("120308ac02"),
            content_type="application/x-protobuf",
        )
        record = GoogleSafeBrowsingProvider("test-key", client=client).lookup(
            "https://example.com/"
        )

        self.assertEqual(record.verdict, ReputationVerdict.UNKNOWN)

    def test_google_safe_browsing_protobuf_match_is_malicious(self) -> None:
        payload = bytes.fromhex(
            "0a31"
            "0a2c"
            "746573747361666562726f7773696e672e61707073706f742e636f6d2f73"
            "2f7068697368696e672e68746d6c"
            "120102"
            "120308ac02"
        )
        client = FakeHTTPClient(
            None,
            content=payload,
            content_type="application/x-protobuf",
        )
        record = GoogleSafeBrowsingProvider("test-key", client=client).lookup(
            "http://testsafebrowsing.appspot.com/s/phishing.html"
        )

        self.assertEqual(record.verdict, ReputationVerdict.MALICIOUS)
        self.assertEqual(record.threat_types, ("SOCIAL_ENGINEERING",))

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

    def test_virustotal_provider_reads_existing_url_report(self) -> None:
        client = FakeHTTPClient(
            {
                "data": {
                    "type": "url",
                    "attributes": {
                        "last_analysis_stats": {
                            "harmless": 63,
                            "malicious": 0,
                            "suspicious": 0,
                            "undetected": 7,
                        },
                        "reputation": 42,
                        "last_analysis_date": 2_000_000_000,
                    },
                }
            }
        )
        provider = VirusTotalURLProvider("vt-test-key", client=client)
        record = provider.lookup("https://example.com/")

        expected_id = base64.urlsafe_b64encode(b"https://example.com/").decode()
        expected_id = expected_id.rstrip("=")
        self.assertIsNotNone(record)
        self.assertEqual(record.harmless, 63)
        self.assertEqual(record.malicious, 0)
        self.assertEqual(client.last_headers, {"x-apikey": "vt-test-key"})
        self.assertEqual(
            client.last_url,
            f"https://www.virustotal.com/api/v3/urls/{expected_id}",
        )

    def test_virustotal_provider_does_not_submit_missing_url(self) -> None:
        client = FakeHTTPClient({}, status_code=404)
        record = VirusTotalURLProvider("vt-test-key", client=client).lookup(
            "https://missing.example/"
        )

        self.assertIsNone(record)
        self.assertEqual(client.last_method, "GET")


class VirusTotalToolTests(unittest.TestCase):
    now = 2_000_000_000.0

    def test_recent_harmless_consensus_is_positive_reputation(self) -> None:
        provider = StubVirusTotalProvider(
            VirusTotalURLRecord(55, 0, 0, 8, 30, int(self.now - 86400))
        )
        observation = VirusTotalURLTool(
            provider, now=lambda: self.now
        ).inspect(URLContext.from_url("https://example.com/"))

        self.assertEqual(observation.verdict, ReputationVerdict.BENIGN)
        self.assertEqual(observation.status, "ok")
        self.assertEqual(observation.evidence[0].code, "known_benign")
        self.assertEqual(provider.last_url, "https://example.com/")

    def test_multiple_malicious_engines_confirm_risk(self) -> None:
        provider = StubVirusTotalProvider(
            VirusTotalURLRecord(4, 3, 0, 50, -12, int(self.now - 86400))
        )
        observation = VirusTotalURLTool(
            provider, now=lambda: self.now
        ).inspect(URLContext.from_url("https://bad.example/"))

        self.assertEqual(observation.verdict, ReputationVerdict.MALICIOUS)
        self.assertEqual(observation.evidence[0].severity, "high")

    def test_mixed_report_is_medium_evidence_not_benign(self) -> None:
        provider = StubVirusTotalProvider(
            VirusTotalURLRecord(50, 1, 0, 5, 0, int(self.now - 86400))
        )
        observation = VirusTotalURLTool(
            provider, now=lambda: self.now
        ).inspect(URLContext.from_url("https://mixed.example/"))

        self.assertEqual(observation.verdict, ReputationVerdict.UNKNOWN)
        self.assertEqual(observation.status, "ok")
        self.assertEqual(observation.evidence[0].severity, "medium")

    def test_stale_report_cannot_create_positive_reputation(self) -> None:
        provider = StubVirusTotalProvider(
            VirusTotalURLRecord(60, 0, 0, 4, 10, int(self.now - 100 * 86400))
        )
        observation = VirusTotalURLTool(
            provider, max_age_days=90, now=lambda: self.now
        ).inspect(URLContext.from_url("https://stale.example/"))

        self.assertEqual(observation.verdict, ReputationVerdict.UNKNOWN)
        self.assertEqual(observation.evidence[0].code, "virustotal_report_stale")

    def test_positive_virustotal_report_resolves_safe_browsing_no_match(self) -> None:
        safe_browsing = GoogleSafeBrowsingProvider(
            "test-key", client=FakeHTTPClient({"threats": []})
        )
        virustotal = StubVirusTotalProvider(
            VirusTotalURLRecord(60, 0, 0, 3, 20, int(time.time()))
        )
        output = URLRiskAgent(
            reputation_provider=safe_browsing,
            virustotal_provider=virustotal,
            require_sandbox=False,
        ).analyze_url("https://example.com/")

        self.assertEqual(output["risk_level"], "low")
        self.assertEqual(output["binary_prediction"], 0)
        self.assertIn("known_benign", [item["code"] for item in output["evidence"]])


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
                        "semantic_signals": [],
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

    def test_model_payload_does_not_expose_fallback_score_weights(self) -> None:
        observation = ToolObservation("fixture", "ok", 42, ())
        self.assertNotIn("score_delta", observation.to_model_payload())

    def test_completed_sandbox_adds_positive_inspection_evidence(self) -> None:
        tool = SandboxPageTool(
            StubSandboxProvider(SandboxRecord("ok", "https://example.com/", (), {}))
        )
        observation = tool.inspect(URLContext.from_url("https://example.com/"))

        self.assertEqual(observation.status, "ok")
        self.assertIn(
            "sandbox_inspection_completed",
            [item.code for item in observation.evidence],
        )

    def test_decision_rejects_explanation_without_observed_evidence(self) -> None:
        payload = json.dumps(
            {
                "risk_level": "medium",
                "risk_score": 55,
                "summary": "A claim without an evidence reference.",
                "recommendation": "Verify independently.",
                "supporting_evidence_codes": [],
                "semantic_signals": [],
            }
        )
        with self.assertRaises(DeepSeekAgentError):
            DeepSeekOrchestrator._parse_decision(payload, ["password_form"])

    def test_decision_accepts_allowlisted_grounded_semantic_signal(self) -> None:
        payload = json.dumps(
            {
                "risk_level": "high",
                "risk_score": 88,
                "summary": "The page impersonates Contoso on an unrelated hostname.",
                "recommendation": "Verify independently.",
                "supporting_evidence_codes": ["brand_domain_mismatch"],
                "semantic_signals": [
                    {
                        "code": "brand_domain_mismatch",
                        "supporting_text": "Contoso account verification",
                    }
                ],
            }
        )

        decision = DeepSeekOrchestrator._parse_decision(
            payload,
            ["sandbox_inspection_completed"],
            "Contoso account verification Sign in to continue",
        )

        self.assertEqual(decision.risk_level, RiskLevel.HIGH)
        self.assertEqual(decision.semantic_evidence[0].source, "deepseek_semantic")
        self.assertEqual(
            decision.semantic_evidence[0].code, "brand_domain_mismatch"
        )

    def test_decision_rejects_ungrounded_semantic_signal(self) -> None:
        payload = json.dumps(
            {
                "risk_level": "high",
                "risk_score": 88,
                "summary": "The page requests a wallet secret.",
                "recommendation": "Verify independently.",
                "supporting_evidence_codes": ["recovery_phrase_request"],
                "semantic_signals": [
                    {
                        "code": "recovery_phrase_request",
                        "supporting_text": "Enter your twelve-word recovery phrase",
                    }
                ],
            }
        )

        with self.assertRaises(DeepSeekAgentError):
            DeepSeekOrchestrator._parse_decision(
                payload,
                ["sandbox_inspection_completed"],
                "Welcome to the example documentation site.",
            )


if __name__ == "__main__":
    unittest.main()
