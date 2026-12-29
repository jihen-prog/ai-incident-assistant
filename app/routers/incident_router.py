"""HTTP contract for incident investigation."""

from fastapi import APIRouter, Depends, Request

from app.schemas.incident_schema import IncidentRequest, IncidentResponse
from app.security.request_guard import authorize_investigation
from app.services import incident_service

router = APIRouter(prefix="/incidents", tags=["Incidents"])


@router.post(
    "/analyze", response_model=IncidentResponse,
    summary="Analyze an application incident",
    description="Analyze sanitized logs, retrieve runbooks, and generate hypotheses for human review.",
    dependencies=[Depends(authorize_investigation)],
    responses={401: {"description": "Invalid application key"}, 413: {"description": "Request too large"},
               429: {"description": "Rate limit reached"}},
)
def analyze_incident(body: IncidentRequest, request: Request) -> IncidentResponse:
    """Delegate to the service using the application's provider and settings."""
    return incident_service.analyze_incident(body, request.app.state.settings,
                                             request.app.state.provider, request.app.state.retriever)
