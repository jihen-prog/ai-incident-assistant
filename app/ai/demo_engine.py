"""Deterministic offline diagnosis, explicitly not an LLM."""

import re

from app.schemas.incident_schema import Diagnosis, Evidence, LogStatistics, RunbookSource

_RULES = (
    ("database-pool", r"connection pool exhausted|too many connections|database (?:connection )?timeout", "Database connection or pool exhaustion", "Inspect active database sessions, pool saturation and slow queries."),
    ("memory-pressure", r"oomkilled|out of memory|outofmemoryerror|heap exhaustion|memory limit exceeded", "Memory pressure or container memory exhaustion", "Inspect memory metrics, limits and container restart events."),
    ("queue-backlog", r"dead letter queue|\bdlq\b|queue backlog|consumer lag|visibility timeout", "Queue backlog or failing consumers", "Inspect queue depth, age, consumer errors and redrive policy."),
    ("authentication", r"\b(?:401|403)\b|access denied|invalid token|expired token|unauthorized", "Authentication or authorization failure", "Verify identity configuration, token expiry and permission changes."),
    ("upstream-timeout", r"\b(?:502|503|504)\b|upstream timeout|gateway timeout|circuit breaker open", "Upstream dependency failure or timeout", "Inspect dependency status, latency and retry rates."),
    ("deployment-readiness", r"crashloopbackoff|readiness probe failed|liveness probe failed|image pull error|startup failure", "Deployment or readiness failure", "Review recent deployments, pod events and startup configuration."),
)


def investigate_demo(stats: LogStatistics, evidence: list[Evidence], sources: list[RunbookSource]) -> Diagnosis:
    """Return conservative hypotheses based on identifiable failure signals."""
    source_ids = {source.id for source in sources}
    matches = []
    for runbook, pattern, cause, action in _RULES:
        ids = [item.id for item in evidence if item.level in ("ERROR", "WARN", "UNKNOWN")
               and re.search(pattern, item.text, re.IGNORECASE)]
        if ids:
            matches.append((runbook, cause, action, ids[:10]))
    summary = f"{stats.errors} error(s), {stats.warnings} warning(s) across {stats.total} log line(s)."
    severity = "high" if stats.errors >= 2 else "medium" if stats.errors or stats.warnings else "unknown" if stats.unknown else "low"
    if len(matches) == 1:
        runbook, cause, action, ids = matches[0]
        return Diagnosis(summary=summary, probable_root_cause=cause + " (hypothesis)",
                        severity=severity, confidence="medium" if len(ids) > 1 else "low",
                        evidence_ids=ids, runbook_ids=[runbook] if runbook in source_ids else [],
                        recommended_actions=[action, "Correlate the signals with recent changes and metrics."],
                        limitations=["Pattern-based offline analysis, not a language model.",
                                     "Logs alone cannot confirm root cause."])
    return Diagnosis(summary=summary,
                     probable_root_cause="Multiple possible failure categories; more evidence is required." if matches else "Insufficient evidence to identify a likely root cause.",
                     severity=severity, confidence="low",
                     evidence_ids=list(dict.fromkeys(item_id for match in matches for item_id in match[3]))[:10]
                                  if matches else [item.id for item in evidence[:3]],
                     runbook_ids=[match[0] for match in matches if match[0] in source_ids][:5],
                     recommended_actions=["Collect correlated error logs, service metrics and recent deployment history."],
                     limitations=["Pattern-based offline analysis, not a language model.", "No root cause has been confirmed."])
