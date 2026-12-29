
"""Unit tests for application log analysis."""

from app.analyzers.log_analyzer import analyze_logs


def test_analyze_logs_counts_severity():
    """Verify log messages are counted by severity."""
    logs = [
        "ERROR: Database connection timeout",
        "WARN: Connection pool exhausted",
        "ERROR: Payment processing failed",
        "INFO: Retrying connection",
    ]

    result = analyze_logs(logs)

    assert result["total"] == 4
    assert result["errors"] == 2
    assert result["warnings"] == 1
    assert result["info"] == 1


def test_analyze_logs_case_insensitive():
    """Verify severity matching is case-insensitive."""
    logs = [
        "error: Connection failed",
        "warn: High memory usage",
        "info: Service started",
    ]

    result = analyze_logs(logs)

    assert result["errors"] == 1
    assert result["warnings"] == 1
    assert result["info"] == 1


def test_timestamp_json_and_unknown_levels():
    """Recognize common log formats without classifying words in messages."""
    logs = [
        "2026-12-08T10:42:15.123Z ERROR Database timeout",
        '{"level":"WARNING","message":"Retrying"}',
        "2026-12-08 10:42:15 [INFO] Healthy",
        "DEBUG: Trace",
        "ERRORISH: Not a severity",
        "Request had ERROR in its message",
        '{"level": "FATAL", "message": "crash"}',
        "{malformed",
    ]
    assert analyze_logs(logs) == {
        "total": 8, "errors": 2, "warnings": 1, "info": 1, "debug": 1, "unknown": 3,
    }


def test_evidence_is_deduplicated_ranked_and_redacted():
    """Retain original input IDs while prioritizing actionable logs."""
    from app.analyzers.log_analyzer import collect_evidence

    evidence = collect_evidence(["INFO: started", "ERROR: password=abc123", "ERROR: password=abc123"], limit=2)
    assert [entry.id for entry in evidence] == ["log-2", "log-1"]
    assert "abc123" not in evidence[0].text
    assert "[REDACTED]" in evidence[0].text
