
"""Tests for FastAPI application configuration and health."""

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_check():
    """Verify that the application health endpoint works."""
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_application_metadata():
    """Verify that the application metadata is configured."""
    assert app.title == "AI Incident Investigation Assistant"
    assert app.version == "0.1.0"



def test_incident_router_registered():
    """Verify that the incident analysis endpoint is accessible."""
    response = client.post(
        "/incidents/analyze",
        json={
            "service_name": "payment-service",
            "logs": ["ERROR: Connection timeout"],
        },
    )

    assert response.status_code == 200

