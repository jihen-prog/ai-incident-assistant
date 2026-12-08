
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
