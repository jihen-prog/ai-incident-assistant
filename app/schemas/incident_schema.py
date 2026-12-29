
"""Pydantic schemas for incident investigation requests and responses."""

from pydantic import BaseModel, Field


class IncidentRequest(BaseModel):
    """Represent an incoming incident investigation request.

    Attributes:
        service_name: Name of the application or microservice
            experiencing the incident.
        logs: Non-empty collection of application log messages
            to be analyzed.
    """

    service_name: str = Field(
        ...,
        min_length=1,
        description="Name of the affected application or microservice.",
        examples=["payment-service"],
    )

    logs: list[str] = Field(
        ...,
        min_length=1,
        description="Application log messages to investigate.",
        examples=[[
            "ERROR: Database connection timeout",
            "WARN: Connection pool exhausted",
        ]],
    )

class LogStatistics(BaseModel):
    """Represent severity statistics extracted from logs.

    Attributes:
        total: Total number of log messages.
        errors: Number of error messages.
        warnings: Number of warning messages.
        info: Number of informational messages.
    """

    total: int = Field(ge=0)
    errors: int = Field(ge=0)
    warnings: int = Field(ge=0)
    info: int = Field(ge=0)


class IncidentResponse(BaseModel):
    """Represent the result of an incident investigation.

    Attributes:
        service: Name of the affected application.
        total_logs: Total number of analyzed logs.
        log_statistics: Extracted log severity statistics.
        status: Current investigation status.
        message: Description of the analysis result.
    """

    service: str
    total_logs: int = Field(ge=0)
    log_statistics: LogStatistics
    status: str
    message: str
