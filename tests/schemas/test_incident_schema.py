
"""Unit tests for incident request validation."""

import pytest
from pydantic import ValidationError

from app.schemas.incident_schema import IncidentRequest


def test_valid_incident_request():
    """Verify that valid incident data creates a model."""
    request = IncidentRequest(
        service_name="payment-service",
        logs=["ERROR: Database timeout"],
    )

    assert request.service_name == "payment-service"
    assert len(request.logs) == 1


def test_empty_service_name():
    """Verify that an empty service name is rejected."""
    with pytest.raises(ValidationError):
        IncidentRequest(
            service_name="",
            logs=["ERROR: Database timeout"],
        )


def test_empty_logs():
    """Verify that an empty log list is rejected."""
    with pytest.raises(ValidationError):
        IncidentRequest(
            service_name="payment-service",
            logs=[],
        )


def test_missing_logs():
    """Verify that logs are required."""
    with pytest.raises(ValidationError):
        IncidentRequest(service_name="payment-service")


@pytest.mark.parametrize("payload", [
    {"service_name": "  ", "logs": ["ERROR"]},
    {"service_name": "svc", "logs": [" "]},
    {"service_name": "svc", "logs": ["x" * 2001]},
    {"service_name": "svc", "logs": ["x"] * 101},
    {"service_name": "svc", "logs": ["x"], "extra": "not allowed"},
])
def test_request_bounds(payload):
    """Reject blank, oversized, and unexpected request fields."""
    with pytest.raises(ValidationError):
        IncidentRequest.model_validate(payload)


def test_response_statistics_reject_negative_values():
    """Reject impossible severity counts."""
    from app.schemas.incident_schema import LogStatistics

    with pytest.raises(ValidationError):
        LogStatistics(total=2, errors=-1, warnings=1, info=0)


def test_nested_response_contract():
    """Serialize a fully typed incident response."""
    from app.schemas.incident_schema import IncidentResponse
    from app.services.incident_service import analyze_incident

    result = analyze_incident(IncidentRequest(service_name="svc", logs=["ERROR: Database connection timeout"]))
    assert isinstance(result, IncidentResponse)
    assert result.model_dump()["log_statistics"]["errors"] == 1
