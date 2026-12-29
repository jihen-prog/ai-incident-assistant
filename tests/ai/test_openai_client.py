"""Test the real adapter boundary with mocked HTTP, never live API calls."""

import json

import httpx
import pytest

from app.ai.openai_client import OpenAIClient, ProviderError
from app.config import Settings
from app.schemas.incident_schema import Evidence, LogStatistics

SETTINGS = Settings(analysis_mode="openai", openai_api_key="fake-key", api_key="local-key")
STATS = LogStatistics(total=1, errors=1, warnings=0, info=0)
EVIDENCE = [Evidence(id="log-1", level="ERROR", text="ERROR: timeout")]
VALID = {
    "summary": "One error.", "probable_root_cause": "Timeout hypothesis",
    "severity": "medium", "confidence": "low", "evidence_ids": ["log-1"],
    "runbook_ids": [], "recommended_actions": ["Inspect latency"],
    "limitations": ["Need metrics"],
}


def response(payload=None, finish="stop", refusal=None):
    """Build a representative provider response envelope."""
    return {"choices": [{"finish_reason": finish, "message": {
        "content": json.dumps(payload or VALID), "refusal": refusal}}],
        "usage": {"prompt_tokens": 50, "completion_tokens": 20}}


def adapter(handler):
    return OpenAIClient(SETTINGS, transport=httpx.MockTransport(handler))


def test_valid_model_response_and_request_contract():
    def handler(request):
        assert request.url.path == "/v1/chat/completions"
        assert request.headers["Authorization"] == "Bearer fake-key"
        body = json.loads(request.content)
        assert body["response_format"] == {"type": "json_object"}
        assert "untrusted evidence" in body["messages"][0]["content"]
        assert body["max_completion_tokens"] == 1200
        return httpx.Response(200, json=response())

    result = adapter(handler).investigate("svc", STATS, EVIDENCE, [])
    assert result.diagnosis.evidence_ids == ["log-1"]
    assert result.input_tokens == 50
    assert result.output_tokens == 20


@pytest.mark.parametrize("payload", [
    {**VALID, "evidence_ids": ["invented"]},
    {**VALID, "runbook_ids": ["invented"]},
    {**VALID, "evidence_ids": []},
    {**VALID, "severity": "critical"},
    {**VALID, "unexpected": True},
])
def test_reject_untrusted_output(payload):
    with pytest.raises(ProviderError):
        adapter(lambda request: httpx.Response(200, json=response(payload))).investigate("svc", STATS, EVIDENCE, [])


@pytest.mark.parametrize("finish,refusal", [("length", None), ("stop", "refused")])
def test_refused_or_truncated_response(finish, refusal):
    with pytest.raises(ProviderError):
        adapter(lambda request: httpx.Response(200, json=response(finish=finish, refusal=refusal))).investigate("svc", STATS, EVIDENCE, [])


@pytest.mark.parametrize("status", [401, 500, 429, 503])
def test_provider_status_failures(status):
    calls = []
    def handler(request):
        calls.append(request)
        return httpx.Response(status, headers={"Retry-After": "0"})
    with pytest.raises(ProviderError):
        adapter(handler).investigate("svc", STATS, EVIDENCE, [])
    assert len(calls) == (2 if status in (429, 503) else 1)


def test_retry_can_recover():
    calls = []
    def handler(request):
        calls.append(request)
        if len(calls) == 1:
            return httpx.Response(429, headers={"Retry-After": "0"})
        return httpx.Response(200, json=response())
    assert adapter(handler).investigate("svc", STATS, EVIDENCE, []).diagnosis.summary == "One error."


def test_network_timeout_is_not_retried():
    def handler(request):
        raise httpx.ReadTimeout("timeout")
    with pytest.raises(ProviderError):
        adapter(handler).investigate("svc", STATS, EVIDENCE, [])


def test_embeddings_sorted_and_validated():
    def handler(request):
        assert request.url.path == "/v1/embeddings"
        return httpx.Response(200, json={"data": [
            {"index": 1, "embedding": [0, 1]}, {"index": 0, "embedding": [1, 0]},
        ]})
    assert adapter(handler).embed(["query", "runbook"]) == [[1.0, 0.0], [0.0, 1.0]]


def test_malformed_embeddings():
    with pytest.raises(ProviderError):
        adapter(lambda request: httpx.Response(200, json={"data": []})).embed(["query"])
