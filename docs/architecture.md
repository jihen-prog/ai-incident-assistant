# Architecture and review notes

## Design

```mermaid
flowchart TD
    A[Client or Swagger] --> B[FastAPI router]
    B --> C[Pydantic request validation]
    C --> D[Incident service]
    D --> E[Severity parsing and redaction]
    E --> F[Runbook retrieval]
    F --> G{Configured mode}
    G -->|Demo| H[Local rule engine]
    G -->|OpenAI| I[Hosted LLM via HTTP adapter]
    I -->|Failure or invalid result| H
    H --> J[Typed incident report]
    I --> J
```

The service orchestrates analysis; the HTTP router remains thin. Pydantic request
and response contracts prevent accidental data-shape changes. The log analyzer
normalizes leading severity, optional ISO-like timestamps and JSON level keys.
Unknown formats are reported rather than silently misclassified. Evidence is
deduplicated and limited to 12 lines, with original line IDs.

Runbooks are indexed as single short documents, with local TF-IDF cosine search
by default. Semantic retrieval can be switched on using OpenAI embeddings and
cosine ranking; this is an in-memory index suited to six sample documents.
For a larger collection, chunk documents, cache versioned embeddings, and
move vectors to pgvector or an equivalent persistent store. Relevance thresholds
are heuristic, not calibrated.

The OpenAI adapter requests JSON and validates output with Pydantic. It checks
citation membership, handles truncated/refused responses, tracks reported input
and output tokens, retries transient 429/503 status responses once, and uses
bounded timeouts. The service reports fallback explicitly. JSON mode plus local
validation is not a guarantee of accurate facts; switching to strict structured
outputs and evaluating a real model are useful next steps.

## Threat model

- Untrusted logs may contain credentials, PII or embedded instructions. Redaction
  and a separate system instruction reduce but cannot eliminate leakage or injection.
- No model-generated code or actions are executed; evidence references are checked.
- Input and output are bounded; no raw payloads are logged by application code.
- Hosted modes require an application key, separate from the model-provider key.
- Rate limits are process-local, reset on restart, and not a monetary hard limit;
  public deployments require TLS, shared rate limits, stronger auth and DLP.
- Runbooks are repository-controlled synthetic documents. No employer material,
  external URL fetching, or user-provided document execution is included.

## Review checklist

1. Start in demo mode and submit examples/database-incident.json.
2. Inspect OpenAPI schema and evidence references.
3. Review the offline tests and evaluation cases; add more ambiguous incidents.
4. If desired, configure a paid model with a tiny budget and perform a controlled
   live evaluation using synthetic logs only. The automated suite uses mock HTTP.
5. Review the PR diff and merge only after resolving any local uncommitted changes.

The design intentionally avoids AWS resources, persistent database, agent
frameworks, and always-on hosting in the initial portfolio version. Docker and CI
are configured; a deployed public service is a separate operational decision.
