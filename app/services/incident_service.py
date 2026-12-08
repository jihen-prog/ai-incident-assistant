
"""Business logic for incident investigation."""

from app.schemas.incident_schema import IncidentRequest
from app.analyzers.log_analyzer import analyze_logs


def analyze_incident(request: IncidentRequest) -> dict:
    """Process an incident investigation request.

    Analyze application logs and return preliminary
    incident statistics.

    Args:
        request: Validated incident information containing
            the service name and application logs.

    Returns:
        dict: Incident information and log severity statistics.
    """
    log_statistics = analyze_logs(request.logs)

    return {
        "service": request.service_name,
        "total_logs": log_statistics["total"],
        "log_statistics": log_statistics,
        "status": "analysis_pending",
        "message": "Incident logs analyzed successfully",
    }
