
"""Utilities for analyzing application log messages."""


def analyze_logs(logs: list[str]) -> dict[str, int]:
    """Count application logs by severity.

    Args:
        logs: Collection of application log messages.

    Returns:
        dict[str, int]: Counts of total, error, warning,
            and informational log messages.
    """
    results = {
        "total": len(logs),
        "errors": 0,
        "warnings": 0,
        "info": 0,
    }

    for log in logs:
        normalized_log = log.strip().upper()

        if normalized_log.startswith("ERROR"):
            results["errors"] += 1
        elif normalized_log.startswith("WARN"):
            results["warnings"] += 1
        elif normalized_log.startswith("INFO"):
            results["info"] += 1

    return results
