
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

    assert result.service == "payment-service"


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

    assert result.total_logs == 3


def test_analyze_incident_returns_completed_status():
    """Verify that offline investigations are completed."""
    request = IncidentRequest(
        service_name="payment-service",
        logs=["ERROR: Database connection timeout"],
    )

    result = analyze_incident(request)

    assert result.status == "completed"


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

    assert result.log_statistics.model_dump() == {
        "total": 3,
        "errors": 1,
        "warnings": 1,
        "info": 1,
        "debug": 0,
        "unknown": 0,
    }


def test_demo_diagnosis_and_citation_integrity():
    """Report the correct likely category with traceable evidence."""
    result = analyze_incident(IncidentRequest(service_name="svc", logs=[
        "ERROR: Database connection timeout", "WARN: Connection pool exhausted",
    ]))
    assert result.mode == "demo"
    assert "pool exhaustion" in result.diagnosis.probable_root_cause
    assert result.diagnosis.runbook_ids == ["database-pool"]
    assert set(result.diagnosis.evidence_ids) <= {entry.id for entry in result.evidence}


def test_uncertain_and_conflicting_signals():
    """Do not invent a confident single diagnosis when signals conflict."""
    for logs in (["INFO: hello"], ["ERROR: OOMKilled", "ERROR: database connection timeout"]):
        result = analyze_incident(IncidentRequest(service_name="svc", logs=logs))
        assert result.diagnosis.confidence == "low"
        assert "evidence" in result.diagnosis.probable_root_cause.lower()


def test_provider_failure_falls_back():
    """LLM failures visibly degrade to the local engine."""
    from app.ai.openai_client import ProviderError
    from app.config import Settings

    class FailedProvider:
        def investigate(self, *args):
            raise ProviderError("unavailable")

        def embed(self, *args):
            raise ProviderError("unavailable")

    settings = Settings(analysis_mode="openai", retrieval_mode="semantic",
                        openai_api_key="test", api_key="test")
    result = analyze_incident(IncidentRequest(service_name="svc", logs=["ERROR: OOMKilled"]), settings, FailedProvider())
    assert result.status == "degraded"
    assert result.mode == "demo"
    assert result.retrieval_mode == "lexical"
    assert len(result.warnings) == 2


def test_provider_receives_redacted_data_and_result_redacted():
    """No raw common credentials are transmitted or echoed."""
    from app.ai.openai_client import ModelResult
    from app.config import Settings
    from app.schemas.incident_schema import Diagnosis

    class FakeProvider:
        def investigate(self, service, stats, evidence, sources):
            assert "secret123" not in str(evidence)
            assert "user@example.com" not in service
            return ModelResult(Diagnosis(
                summary="password=secret456", probable_root_cause="Timeout hypothesis",
                severity="medium", confidence="low", evidence_ids=[evidence[0].id],
                runbook_ids=[], recommended_actions=["Investigate timeout"],
                limitations=["Need metrics"],
            ), 10, 5)

    settings = Settings(analysis_mode="openai", openai_api_key="test", api_key="test")
    result = analyze_incident(IncidentRequest(service_name="user@example.com", logs=["ERROR: password=secret123"]), settings, FakeProvider())
    assert result.mode == "openai"
    assert result.input_tokens == 10
    assert result.output_tokens == 5
    assert "secret456" not in result.diagnosis.summary
