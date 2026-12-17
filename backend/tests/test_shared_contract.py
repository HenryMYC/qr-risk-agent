"""One contract shared with the UI, including failure and redaction boundaries."""

import json
from copy import deepcopy
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.contracts.models_v2 import AnalysisResponseV2, ErrorResponseV2, PayloadType

CONTRACTS = Path(__file__).resolve().parents[2] / "contracts"
EXAMPLES = json.loads((CONTRACTS / "examples.json").read_text(encoding="utf-8"))
SUCCESS = {**EXAMPLES["payloads"], **EXAMPLES["context"]}


@pytest.mark.parametrize("name", SUCCESS)
def test_shared_success_round_trip(name):
    raw = SUCCESS[name]
    assert AnalysisResponseV2.parse_obj(raw).dict() == raw


@pytest.mark.parametrize("name", EXAMPLES["errors"])
def test_shared_error_round_trip(name):
    raw = EXAMPLES["errors"][name]
    assert ErrorResponseV2.parse_obj(raw).dict() == raw


def test_published_contract_matches_running_endpoint(client):
    pinned = json.loads((CONTRACTS / "qr.openapi.json").read_text(encoding="utf-8"))
    live = client.get("/openapi.json").json()
    assert pinned["openapi"] == live["openapi"]
    assert pinned["paths"]["/api/analyze-qr"] == live["paths"]["/api/analyze-qr"]
    schemas = pinned["components"]["schemas"]
    for key, schema in schemas.items():
        assert schema == live["components"]["schemas"][key]
    tags = set(schemas["PayloadView"]["discriminator"]["mapping"])
    assert tags == {t.value for t in PayloadType}
    assert tags == {item["payload"]["payload_type"] for item in EXAMPLES["payloads"].values()}
    assert "additionalProperties" not in schemas["PayloadView"]
    assert "payment_kind" in schemas["PaymentDetails"]["required"]
    assert {"type": "null"} in schemas["PaymentDetails"]["properties"]["payment_kind"]["anyOf"]


@pytest.mark.parametrize("name", EXAMPLES["payloads"])
def test_private_detail_keys_fail_closed(name):
    raw = deepcopy(SUCCESS[name])
    raw["payload"]["details"]["password"] = "never-serialize"
    with pytest.raises(ValidationError):
        AnalysisResponseV2.parse_obj(raw)


@pytest.mark.parametrize("name,change", [
    ("wifi", {"password_present": "false"}),
    ("plainText", {"text_length": -1}),
    ("payment", {"action": "add_contact"}),
    ("payment", {"payment_kind": 12}),
    ("unknown", {"length": True}),
])
def test_wrong_detail_value(name, change):
    raw = deepcopy(SUCCESS[name])
    raw["payload"]["details"].update(change)
    with pytest.raises(ValidationError):
        AnalysisResponseV2.parse_obj(raw)


def test_payment_contract_rejects_omission_wrong_branch_and_web_prediction():
    raw = deepcopy(SUCCESS["payment"])
    del raw["payload"]["details"]["payment_kind"]
    with pytest.raises(ValidationError):
        AnalysisResponseV2.parse_obj(raw)
    raw["payload"]["details"] = SUCCESS["wifi"]["payload"]["details"]
    with pytest.raises(ValidationError):
        AnalysisResponseV2.parse_obj(raw)
    raw = deepcopy(SUCCESS["monashPaymentMismatch"])
    raw["assessment"]["binary_prediction"] = 1
    with pytest.raises(ValidationError):
        AnalysisResponseV2.parse_obj(raw)
