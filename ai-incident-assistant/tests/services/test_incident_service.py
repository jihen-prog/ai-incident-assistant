
"""Unit tests for the incident investigation service."""

from app.schemas.incident_schema import IncidentRequest
from app.services.incident_service import analyze_incident


def test_analyze_incident_returns_service_name():
    """Verify that the analysis identifies the affected service."""
    request = IncidentRequest(
        service_name="payment-service",
        logs=["ERROR: Database connection timeout"],
    )

    result = analyze_incident(request)

    assert result["service"] == "payment-service"


def test_analyze_incident_counts_logs():
    """Verify that the service counts submitted log entries."""
    request = IncidentRequest(
        service_name="payment-service",
        logs=[
            "ERROR: Database connection timeout",
            "WARN: Connection pool exhausted",
            "INFO: Retrying connection",
        ],
    )

    result = analyze_incident(request)

    assert result["total_logs"] == 3


def test_analyze_incident_returns_pending_status():
    """Verify that incidents are initially marked as pending."""
    request = IncidentRequest(
        service_name="payment-service",
        logs=["ERROR: Database connection timeout"],
    )

    result = analyze_incident(request)

    assert result["status"] == "analysis_pending"


def test_analyze_incident_includes_log_statistics():
    """Verify the service includes severity statistics."""
    request = IncidentRequest(
        service_name="payment-service",
        logs=[
            "ERROR: Database connection timeout",
            "WARN: Connection pool exhausted",
            "INFO: Retrying connection",
        ],
    )

    result = analyze_incident(request)

    assert result["log_statistics"] == {
        "total": 3,
        "errors": 1,
        "warnings": 1,
        "info": 1,
    }
