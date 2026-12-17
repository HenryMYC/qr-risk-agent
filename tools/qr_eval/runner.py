"""In-process HTTP evaluation. Only image bytes reach the application."""

import logging
import os
import platform
import shutil
import subprocess
import sys
from contextlib import contextmanager
from importlib.metadata import version
from unittest.mock import patch

from .dataset import ROOT, digest, image_path, require, sha


def code_info():
    def git(*args):
        if not shutil.which("git"):
            return ""
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()

    files = [p for directory in ("backend/app", "agent", "tools/qr_eval")
             for p in (ROOT / directory).rglob("*.py") if "test" not in p.relative_to(ROOT).parts]
    return {
        "head": git("rev-parse", "HEAD") or None,
        "dirty": bool(git("status", "--porcelain", "--", "backend/app", "agent", "tools", "contracts")),
        "source_sha256": digest({str(p.relative_to(ROOT)): sha(p.read_bytes()) for p in files}),
        "policy_sha256": digest({p.name: sha(p.read_bytes()) for p in (ROOT / "agent").glob("*.py")}),
        "contract_sha256": sha((ROOT / "contracts/qr.openapi.json").read_bytes()),
    }


def profile(ocr):
    engine = None
    if ocr == "tesseract":
        binary = shutil.which("tesseract")
        require(binary, "Tesseract not found. Install it or use --ocr off for a degradation run.")
        engine = subprocess.check_output([binary, "--version"], text=True, timeout=10).splitlines()[0]
    return {
        "agent": "local-rules", "external_providers": False, "sandbox": False,
        "ocr": ocr, "ocr_engine": engine, "python": platform.python_version(),
        "dependencies": {name: version(name) for name in (
            "opencv-python-headless", "numpy", "pydantic", "fastapi", "httpx"
        )},
    }


@contextmanager
def local_client(ocr):
    """Explicit dependency injection keeps live provider configuration out of this run."""
    from fastapi.testclient import TestClient
    from agent import MultiTypeAgent, URLRiskAgent

    # app.main creates a default ASGI app on import. Ignore local .env settings
    # even for that unused app. Preserve the OCR executable and language path.
    environment = {k: os.environ[k] for k in ("PATH", "TESSDATA_PREFIX", "HOME", "LANG") if k in os.environ}
    environment["USE_MOCK_AGENT"] = "false"
    with patch.dict(os.environ, environment, clear=True), patch("dotenv.load_dotenv", return_value=False):
        from app.agent.service import RealAgentService
        from app.config import Settings
        from app.main import create_app

        class ObservedService(RealAgentService):
            decoded_hash = None

            def analyze_payload(self, payload, image_context, analysis_id):
                # Never include decoded content or its hash in saved results.
                self.decoded_hash = sha(payload.raw_content.encode())
                return super().analyze_payload(payload, image_context, analysis_id)

        web = URLRiskAgent()
        analyzer = MultiTypeAgent(url_trace_analyzer=web.analyze_url_with_trace)
        service = ObservedService(web.analyze_url, analyzer.analyze_payload)
        app = create_app(settings=Settings.from_env(), agent_service=service)
        logger = logging.getLogger("fit5238.backend")
        with patch.object(logger, "disabled", True), TestClient(app, raise_server_exceptions=False) as client:
            if ocr == "off":
                with patch("app.services.image_context.which", return_value=None):
                    yield client, service
            else:
                yield client, service


def observe(client, image, mime):
    """Whitelist recorded fields. No free text, URLs, secrets or OCR contents."""
    from app.contracts.models_v2 import AnalysisResponseV2, ErrorResponseV2

    response = client.post("/api/analyze-qr", files={"file": ("case", image, mime)})
    actual = {"http": response.status_code}
    try:
        if response.status_code == 200:
            result = AnalysisResponseV2.parse_obj(response.json())
            a = result.assessment
            actual.update(
                payload_type=result.payload.payload_type, ocr=result.image_context.extraction_status,
                context=a.context_assessment.status, risk=a.risk_level, score=a.risk_score,
                binary=a.binary_prediction,
            )
        else:
            actual["error"] = ErrorResponseV2.parse_obj(response.json()).error.code
    except ValueError:
        actual["invalid_response"] = True
    return actual


def score(row, actual, decoded_hash):
    success = row["decode_expected"] == "success"
    ctx = row["expected_context_match"]
    label = row["binary_label"]
    expected = {"http": 200 if success else 422}
    checks = {"contract": not actual.get("invalid_response", False)}
    if not success:
        expected["error"] = "QR_NOT_FOUND"
        checks["decode"] = actual["http"] == 422 and actual.get("error") == "QR_NOT_FOUND"
    else:
        checks["decode"] = actual["http"] == 200 and checks["contract"]
        checks["content"] = decoded_hash == sha(row["expected_raw_payload"].encode())
        expected.update(payload_type=row["expected_payload_type"],
                        context="not_assessed" if ctx == "neutral" else ctx,
                        risk=row["expected_risk_level"])
        if label:
            expected["binary"] = int(label)
        # Unexpected failures remain in the denominator of every applicable metric.
        for key in ("payload_type", "context", "risk", "binary"):
            if key in expected:
                checks[key] = expected[key] == actual.get(key)
    return {
        "case_id": row["case_id"], "base_case_id": row["base_case_id"],
        "split": row["split"], "expected": expected, "actual": actual, "checks": checks,
    }


def evaluate(rows, frozen, ocr, root=ROOT):
    if str(root / "backend") not in sys.path:
        sys.path.insert(0, str(root / "backend"))
    results = []
    with local_client(ocr) as (client, service):
        for row in rows:
            path = image_path(root, row)
            data = path.read_bytes()
            require(sha(data) == frozen["cases"][row["case_id"]]["image"], "Image changed during run")
            mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
            service.decoded_hash = None
            actual = observe(client, data, mime)
            results.append(score(row, actual, service.decoded_hash))
    return results
