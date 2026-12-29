# AI Incident Investigation Assistant

A Python/FastAPI backend that turns application logs into a structured incident
investigation: severity metrics, evidence references, relevant troubleshooting
runbooks, probable causes and recommended diagnostic actions.

**Default mode is free and offline.** It uses deterministic rules and TF-IDF
retrieval, not an LLM. Optional OpenAI mode uses a real language model and optional
semantic embeddings when you explicitly configure your own API credentials.
The tool suggests hypotheses; it never executes remediation or changes infrastructure.

## Quick start (macOS / Linux, Python 3.12)

```bash
git clone https://github.com/jihen-prog/ai-incident-assistant.git
cd ai-incident-assistant
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m uvicorn app.main:app --reload
```

If reviewing an unmerged branch, fetch it and switch to it before installing.
For an existing checkout, reuse your virtual environment.

Open **http://127.0.0.1:8000/docs** for Swagger UI, or run:

```bash
curl -fsS http://127.0.0.1:8000/health
curl -fsS http://127.0.0.1:8000/incidents/analyze \
  -H 'Content-Type: application/json' \
  -d @examples/database-incident.json
```

The example returns four log lines, two errors, one warning, one info line,
a tentative database connection/pool diagnosis, evidence IDs and cited runbooks.
A real incident needs metrics, traces and human confirmation.

## API

| Method | Path | Description |
|---|---|---|
| GET | /health | Liveness (does not contact AI provider) |
| POST | /incidents/analyze | Typed incident report for submitted log lines |
| GET | /docs | Interactive OpenAPI documentation |

The investigation response includes:
- original-compatible service name, total logs, and severity statistics (now with debug and unknown counts)
- status: completed or degraded; mode: demo or openai
- retrieval mode: lexical or semantic
- diagnosis with severity, qualitative confidence, evidence/runbook IDs, actions and limitations
- redacted evidence, retrieved sources with similarity scores
- warnings, processing time and provider token counts when reported

HTTP 422 indicates invalid input, 413 an oversized request, 401 missing/incorrect
application credentials, and 429 the local investigation rate limit. If an optional
provider fails, the API returns a clearly labelled degraded result rather than
claiming that an LLM succeeded. The previous analysis_pending placeholder status
has intentionally been replaced.

## Enable actual AI (optional; may incur charges)

Copy the example config and edit your local, ignored file:

```bash
cp .env.example .env
```

Set ANALYSIS_MODE=openai, OPENAI_API_KEY to your own API key, and API_KEY
to a separate application access key (generate one with
`python -c 'import secrets; print(secrets.token_urlsafe(32))'`).
Keep RETRIEVAL_MODE=lexical to avoid embedding charges, or set semantic
to use the OpenAI embeddings endpoint. Restart the server after editing.
In Swagger, click Authorize and supply your application API_KEY;
when using curl, pass the X-API-Key header with that key.

The default model is configurable. Confirm its availability and pricing for your
account before enabling hosted modes. A ChatGPT subscription does not provide
API credits. No deployment or paid service is required to run this project.
The limits restrict request size, selected logs, output tokens, retries and
requests per minute, but are **not a guaranteed billing cap**. Semantic mode
embeds both the query and the small runbook collection on each investigation
(no persistent vector database). Set provider-side budgets/alerts separately.

Official API references:
- [JSON / structured output guide](https://developers.openai.com/api/docs/guides/structured-outputs)
- [Chat Completions API](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create)
- [Embeddings guide](https://developers.openai.com/api/docs/guides/embeddings)

## Tests and evaluation

```bash
python -m pytest -v
python -m pytest -q --cov=app --cov-report=term-missing --cov-fail-under=85
python -m scripts.evaluate
```

Unit tests mirror production modules. HTTP integration tests exercise FastAPI
without a running server. Hosted-provider behavior is tested with fake HTTP
responses: success, timeouts, errors, retries, malformed responses and invalid
references. No real API keys or paid calls are needed. The separate evaluation
checks nine deterministic synthetic scenarios; it is not a benchmark of live
LLM accuracy. CI runs tests, offline evaluation and a Docker smoke check.

## Docker

```bash
docker compose up --build
```

This binds the published port to localhost and defaults to offline demo mode.
No AWS account or database is required. To stop: `docker compose down`.
For public hosting, add TLS, authenticated gateway, shared rate limits, secret
management, monitoring and stronger data-loss prevention. Cloud deployment is
deliberately not provisioned.

## Code map

```text
app/
  main.py                  application factory and health
  config.py                environment settings
  routers/incident_router.py
  schemas/incident_schema.py
  services/incident_service.py
  analyzers/log_analyzer.py
  retrieval/runbook_retriever.py
  runbooks/                 six synthetic documents
  ai/demo_engine.py         local pattern engine
  ai/openai_client.py       optional model and embeddings adapter
  security/                redaction, body guard, authentication, rate limit
tests/                     unit and integration tests
evaluations/               synthetic regression cases
scripts/evaluate.py        repeatable offline evaluation
examples/                  demo payload
docs/architecture.md       design choices and tradeoffs
```

## Security and scope

Use synthetic or authorized, pre-sanitized logs only. Best-effort regex masking
does not catch every sensitive value; logs can contain private data, credentials
and prompt injection. Provider output is validated against a Pydantic schema and
citations must reference supplied IDs, but that does not prove every statement is
accurate or safe. There are no execution tools or automatic remediation. The
application does not persist submitted logs. Authentication and rate limiting
are intentionally lightweight, single-process controls, not production IAM.

See [architecture and review notes](docs/architecture.md) for the tradeoffs and
next steps.
