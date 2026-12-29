"""Validated contracts for incident requests, evidence, and reports."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

LogLine = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


class IncidentRequest(BaseModel):
    """Accept bounded, nonblank logs from a named application."""

    model_config = ConfigDict(extra="forbid")

    service_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)] = Field(
        description="Affected application or microservice.", examples=["payment-service"]
    )
    logs: list[LogLine] = Field(
        min_length=1, max_length=100,
        description="Application log lines; use synthetic or sanitized data.",
        examples=[["ERROR: Database connection timeout", "WARN: Connection pool exhausted"]],
    )


class LogStatistics(BaseModel):
    """Count recognized severity levels alongside the total."""

    total: int = Field(ge=0)
    errors: int = Field(ge=0)
    warnings: int = Field(ge=0)
    info: int = Field(ge=0)
    debug: int = Field(default=0, ge=0)
    unknown: int = Field(default=0, ge=0)


class Evidence(BaseModel):
    """A reference to a sanitized input log; IDs are assigned server-side."""

    id: str
    level: str
    text: str


class RunbookSource(BaseModel):
    """Retrieved troubleshooting document and similarity score."""

    id: str
    title: str
    excerpt: str
    score: float = Field(ge=0, le=1)


class Diagnosis(BaseModel):
    """Structured recommendation returned by a local or hosted engine."""

    model_config = ConfigDict(extra="forbid")

    summary: Text
    probable_root_cause: Text
    severity: Literal["low", "medium", "high", "unknown"]
    confidence: Literal["low", "medium", "high"]
    evidence_ids: list[str] = Field(max_length=10)
    runbook_ids: list[str] = Field(max_length=5)
    recommended_actions: list[Text] = Field(min_length=1, max_length=6)
    limitations: list[Text] = Field(min_length=1, max_length=5)


class IncidentResponse(BaseModel):
    """Full API response, including explicit analysis provenance."""

    service: str
    total_logs: int = Field(ge=0)
    log_statistics: LogStatistics
    status: Literal["completed", "degraded"]
    message: str
    mode: Literal["demo", "openai"]
    retrieval_mode: Literal["lexical", "semantic"]
    diagnosis: Diagnosis
    evidence: list[Evidence]
    sources: list[RunbookSource]
    warnings: list[str] = Field(default_factory=list)
    processing_ms: int = Field(ge=0)
    input_tokens: int | None = None
    output_tokens: int | None = None
