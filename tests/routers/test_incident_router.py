
"""HTTP endpoint tests for the incident router."""

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_analyze_incident_success():
    """Verify that a valid incident request returns HTTP 200."""
    payload = {
        "service_name": "payment-service",
        "logs": [
            "ERROR: Database connection timeout",
            "WARN: Connection pool exhausted",
        ],
    }

    response = client.post("/incidents/analyze", json=payload)

    assert response.status_code == 200

    data = response.json()
    assert data["service"] == "payment-service"
    assert data["total_logs"] == 2
    assert data["status"] == "completed"


def test_analyze_incident_empty_logs():
    """Verify that requests without log entries are rejected."""
    payload = {
        "service_name": "payment-service",
        "logs": [],
    }

    response = client.post("/incidents/analyze", json=payload)

    assert response.status_code == 422


def test_analyze_incident_missing_service():
    """Verify that the service name is required."""
    payload = {
        "logs": ["ERROR: Connection timeout"],
    }

    response = client.post("/incidents/analyze", json=payload)

    assert response.status_code == 422


def test_analyze_incident_returns_log_statistics():
    """Verify the API returns severity counts from the analyzer."""
    response = client.post(
        "/incidents/analyze",
        json={
            "service_name": "payment-service",
            "logs": [
                "ERROR: Database connection timeout",
                "WARN: Connection pool exhausted",
                "ERROR: Payment processing failed",
                "INFO: Retrying connection",
            ],
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["service"] == "payment-service"
    assert data["total_logs"] == 4
    assert data["log_statistics"] == {
        "total": 4,
        "errors": 2,
        "warnings": 1,
        "info": 1,
        "debug": 0,
        "unknown": 0,
    }


def test_openapi_contains_typed_response():
    """Document the response contract in Swagger/OpenAPI."""
    result = client.get("/openapi.json").json()
    schema = result["paths"]["/incidents/analyze"]["post"]["responses"]["200"]["content"]["application/json"]["schema"]
    assert schema["$ref"].endswith("/IncidentResponse")


def test_full_report_is_traceable():
    """Validate response provenance, evidence, sources, and status."""
    response = client.post("/incidents/analyze", json={
        "service_name": "payment-service", "logs": ["ERROR: Database connection timeout", "WARN: Connection pool exhausted"]
    })
    assert response.status_code == 200
    report = response.json()
    assert report["mode"] == "demo"
    assert report["retrieval_mode"] == "lexical"
    assert report["diagnosis"]["evidence_ids"]
    assert set(report["diagnosis"]["runbook_ids"]) <= {source["id"] for source in report["sources"]}
