"""Application factory and health endpoint for the incident assistant."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.ai.openai_client import OpenAIClient
from app.config import Settings
from app.retrieval.runbook_retriever import RunbookRetriever
from app.routers import incident_router
from app.security.request_guard import BodyLimit, RateLimiter


def create_app(settings: Settings | None = None, provider: OpenAIClient | None = None) -> FastAPI:
    """Build an isolated application instance for local use or tests."""
    settings = settings if settings is not None else Settings()
    application = FastAPI(
        title="AI Incident Investigation Assistant",
        description="Evidence-based application incident investigation. Default demo mode uses no external API.",
        version="0.2.0",
    )
    application.state.settings = settings
    application.state.provider = provider
    application.state.retriever = RunbookRetriever()
    application.state.limiter = RateLimiter(settings.requests_per_minute)
    application.add_middleware(BodyLimit)
    application.include_router(incident_router.router)

    @application.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        # Pydantic errors normally echo inputs; never echo potentially sensitive logs.
        del request
        return JSONResponse(status_code=422, content={"detail": [
            {"loc": list(error["loc"]), "type": error["type"], "msg": "Invalid request field"}
            for error in exc.errors()
        ]})

    @application.get("/health", tags=["Health"])
    def health_check() -> dict[str, str]:
        """Return liveness without calling the model or other paid services."""
        return {"status": "healthy"}

    return application


app = create_app()
