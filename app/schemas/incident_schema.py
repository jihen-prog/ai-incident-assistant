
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
