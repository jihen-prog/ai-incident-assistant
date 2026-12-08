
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
