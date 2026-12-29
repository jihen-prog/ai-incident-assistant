"""Authentication, rate limiting, request size and sensitive data tests."""

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.security.redaction import redact

PAYLOAD = {"service_name": "svc", "logs": ["ERROR: database connection timeout"]}


def test_authentication_and_rate_limit():
    client = TestClient(create_app(Settings(api_key="local-key", requests_per_minute=1)))
    assert client.post("/incidents/analyze", json=PAYLOAD).status_code == 401
    assert client.post("/incidents/analyze", json=PAYLOAD, headers={"X-API-Key": "wrong"}).status_code == 401
    assert client.post("/incidents/analyze", json=PAYLOAD, headers={"X-API-Key": "local-key"}).status_code == 200
    assert client.post("/incidents/analyze", json=PAYLOAD, headers={"X-API-Key": "local-key"}).status_code == 429
    assert client.get("/health").status_code == 200


def test_body_limit():
    client = TestClient(create_app(Settings()))
    assert client.post("/incidents/analyze", content=b"x" * (512 * 1024 + 1)).status_code == 413


def test_validation_does_not_echo_sensitive_input():
    client = TestClient(create_app(Settings()))
    response = client.post("/incidents/analyze", json={"service_name": "svc", "logs": [{"secret": "do-not-echo"}]})
    assert response.status_code == 422
    assert "do-not-echo" not in response.text


@pytest.mark.parametrize("value,secret", [
    ("password=supersecret", "supersecret"),
    ('{"token":"my-secret"}', "my-secret"),
    ("Bearer abcdefghijklmnop", "abcdefghijklmnop"),
    ("user@example.com", "user@example.com"),
    ("postgres://user:password@host", "user:password"),
    ("api_key=abc123", "abc123"),
    ("sk-testabcdefghijk", "sk-testabcdefghijk"),
])
def test_redact_common_secrets(value, secret):
    assert secret not in redact(value)


def test_paid_mode_requires_credentials_and_app_key():
    with pytest.raises(ValueError):
        Settings(analysis_mode="openai")
    with pytest.raises(ValueError):
        Settings(analysis_mode="openai", openai_api_key="test")
