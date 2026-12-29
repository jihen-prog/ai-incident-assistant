"""Parse plain, timestamped, and structured JSON application logs."""

import json
import re
from collections import Counter

from app.schemas.incident_schema import Evidence
from app.security.redaction import redact

_LEVELS = {"ERROR": "ERROR", "FATAL": "ERROR", "CRITICAL": "ERROR",
           "WARN": "WARN", "WARNING": "WARN", "INFO": "INFO",
           "DEBUG": "DEBUG", "TRACE": "DEBUG"}
_PREFIX = re.compile(
    r"^(?:(?:\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}"
    r"(?:[.,]\d+)?(?:Z|[+-]\d{2}:?\d{2})?)\s+)?"
    r"\[?(ERROR|FATAL|CRITICAL|WARNING|WARN|INFO|DEBUG|TRACE)\]?(?=\s|:|$)",
    re.IGNORECASE,
)


def parse_level(log: str) -> str:
    """Extract a supported severity; unknown formats are counted separately."""
    if log.lstrip().startswith("{"):
        try:
            data = json.loads(log)
            if isinstance(data, dict):
                level = data.get("level", data.get("severity", data.get("levelname", "")))
                return _LEVELS.get(str(level).upper(), "UNKNOWN")
        except (ValueError, RecursionError):
            return "UNKNOWN"
    match = _PREFIX.match(log.strip())
    return _LEVELS.get(match.group(1).upper(), "UNKNOWN") if match else "UNKNOWN"


def analyze_logs(logs: list[str]) -> dict[str, int]:
    """Return deterministic severity counts for all input lines."""
    counts = Counter(parse_level(log) for log in logs)
    return {"total": len(logs), "errors": counts["ERROR"], "warnings": counts["WARN"],
            "info": counts["INFO"], "debug": counts["DEBUG"], "unknown": counts["UNKNOWN"]}


def collect_evidence(logs: list[str], limit: int = 12) -> list[Evidence]:
    """Select bounded, sanitized evidence, prioritizing errors and warnings."""
    order = {"ERROR": 0, "WARN": 1, "UNKNOWN": 2, "INFO": 3, "DEBUG": 4}
    ranked = sorted(enumerate(logs), key=lambda pair: order[parse_level(pair[1])])
    seen: set[str] = set()
    evidence: list[Evidence] = []
    for index, log in ranked:
        safe = redact(log)
        if safe in seen:
            continue
        seen.add(safe)
        evidence.append(Evidence(id=f"log-{index + 1}", level=parse_level(log), text=safe))
        if len(evidence) >= limit:
            break
    return evidence
