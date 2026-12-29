"""Coordinate sanitized log evidence, retrieval and incident diagnosis."""

import logging
from time import perf_counter

from app.ai.demo_engine import investigate_demo
from app.ai.openai_client import OpenAIClient, ProviderError
from app.analyzers.log_analyzer import analyze_logs, collect_evidence
from app.config import Settings
from app.retrieval.runbook_retriever import RunbookRetriever
from app.schemas.incident_schema import Diagnosis, IncidentRequest, IncidentResponse, LogStatistics
from app.security.redaction import redact

logger = logging.getLogger(__name__)


def analyze_incident(request: IncidentRequest, settings: Settings | None = None,
                     provider: OpenAIClient | None = None,
                     retriever: RunbookRetriever | None = None) -> IncidentResponse:
    """Generate a report; degrade safely if optional remote features fail.

    No user data is persisted. The provider receives only selected, redacted
    evidence and synthetic runbooks, not the full input or any API tools.
    """
    started = perf_counter()
    settings = settings if settings is not None else Settings()
    retriever = retriever if retriever is not None else RunbookRetriever()
    service = redact(request.service_name)
    stats = LogStatistics(**analyze_logs(request.logs))
    evidence = collect_evidence(request.logs)
    query = " ".join(item.text for item in evidence)
    warnings: list[str] = []
    if settings.analysis_mode == "openai" or settings.retrieval_mode == "semantic":
        provider = provider if provider is not None else OpenAIClient(settings)

    retrieval_mode = settings.retrieval_mode
    try:
        sources = retriever.retrieve(query, embed=provider.embed if retrieval_mode == "semantic" and provider else None)
    except (ProviderError, ValueError):
        sources = retriever.retrieve(query)
        retrieval_mode = "lexical"
        warnings.append("Semantic retrieval unavailable; used local lexical retrieval.")

    mode = settings.analysis_mode
    input_tokens = output_tokens = None
    if mode == "openai" and provider:
        try:
            result = provider.investigate(service, stats, evidence, sources)
            diagnosis = result.diagnosis
            # Redact again in case the model reproduces sensitive-looking text.
            data = diagnosis.model_dump()
            for field in ("summary", "probable_root_cause"):
                data[field] = redact(data[field])
            for field in ("recommended_actions", "limitations"):
                data[field] = [redact(value) for value in data[field]]
            diagnosis = Diagnosis.model_validate(data)
            input_tokens, output_tokens = result.input_tokens, result.output_tokens
        except (ProviderError, ValueError):
            mode = "demo"
            warnings.append("LLM analysis unavailable or invalid; used deterministic offline analysis.")
            diagnosis = investigate_demo(stats, evidence, sources)
    else:
        diagnosis = investigate_demo(stats, evidence, sources)

    elapsed = int((perf_counter() - started) * 1000)
    logger.info("incident_analysis mode=%s retrieval=%s duration_ms=%d logs=%d degraded=%s",
                mode, retrieval_mode, elapsed, stats.total, bool(warnings))
    return IncidentResponse(
        service=service, total_logs=stats.total, log_statistics=stats,
        status="degraded" if warnings else "completed",
        message="Incident investigation completed; findings are hypotheses for human review.",
        mode=mode, retrieval_mode=retrieval_mode, diagnosis=diagnosis,
        evidence=evidence, sources=sources, warnings=warnings, processing_ms=elapsed,
        input_tokens=input_tokens, output_tokens=output_tokens,
    )
