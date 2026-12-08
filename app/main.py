
"""Application entry point for the AI Incident Investigation Assistant."""

from fastapi import FastAPI

from app.routers import incident_router


app = FastAPI(
    title="AI Incident Investigation Assistant",
    description=(
        "An AI-powered backend for investigating application "
        "incidents using logs, runbooks, and LLMs."
    ),
    version="0.1.0",
)

app.include_router(incident_router.router)


@app.get("/health", tags=["Health"])
def health_check():
    """Return the application's health status.

    Returns:
        dict: A health status indicating the API is running.
    """
    return {"status": "healthy"}
