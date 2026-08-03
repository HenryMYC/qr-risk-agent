import pytest
from pydantic import ValidationError

from app.schemas import AgentResult
from tests.conftest import valid_agent_result


@pytest.mark.parametrize("score", [-1, 101, 8.5, "8"])
def test_risk_score_must_be_integer_from_zero_to_one_hundred(score) -> None:
    result = valid_agent_result()
    result["risk_score"] = score

    with pytest.raises(ValidationError):
        AgentResult.parse_obj(result)


def test_risk_level_rejects_values_outside_frozen_enum() -> None:
    result = valid_agent_result()
    result["risk_level"] = "safe"

    with pytest.raises(ValidationError):
        AgentResult.parse_obj(result)


def test_binary_prediction_accepts_null_for_unknown() -> None:
    result = valid_agent_result()
    result["binary_prediction"] = None
    result["risk_level"] = "unknown"
    result["risk_score"] = 50

    parsed = AgentResult.parse_obj(result)

    assert parsed.binary_prediction is None
    assert parsed.risk_level == "unknown"


def test_binary_prediction_rejects_boolean() -> None:
    result = valid_agent_result()
    result["binary_prediction"] = True

    with pytest.raises(ValidationError):
        AgentResult.parse_obj(result)

