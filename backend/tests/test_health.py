from datetime import datetime, timedelta

from fastapi.testclient import TestClient


def test_health_ok(client):
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "healthy"
    assert body["model_status"]["model_version"] == "controlled-test-model"


def test_health_options_cors(client):
    resp = client.options(
        "/api/v1/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "Content-Type",
        },
    )
    assert resp.status_code == 200
    assert resp.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert resp.headers.get("access-control-allow-credentials") != "true"
    allow_methods = {
        m.strip().upper()
        for m in resp.headers.get("access-control-allow-methods", "").split(",")
        if m.strip()
    }
    assert "PUT" not in allow_methods
    assert "DELETE" not in allow_methods
    allow_headers = [
        h.strip().lower()
        for h in resp.headers.get("access-control-allow-headers", "").split(",")
        if h.strip()
    ]
    assert "*" not in allow_headers
    assert "content-type" in allow_headers
    # Starlette's CORSMiddleware merges SAFELISTED_HEADERS with configured allow_headers.
    assert set(allow_headers) == {
        "accept",
        "accept-language",
        "content-language",
        "content-type",
    }


def test_cors_rejects_disallowed_method_and_header(client):
    for method in ("PUT", "DELETE"):
        resp = client.options(
            "/api/v1/health",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": method,
            },
        )
        assert resp.status_code == 400
    resp = client.options(
        "/api/v1/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "X-Custom-Header",
        },
    )
    assert resp.status_code == 400


def test_invalid_host_rejected_with_security_headers(client):
    resp = client.get("/api/v1/health", headers={"Host": "evil.example"})
    assert resp.status_code == 400
    assert "Invalid host header" in resp.text
    assert resp.headers.get("x-content-type-options") == "nosniff"
    assert resp.headers.get("x-frame-options") == "DENY"
    assert resp.headers.get("referrer-policy") == "no-referrer"
    assert resp.headers.get("cache-control") == "no-store"


def test_default_allowed_hosts_has_no_wildcard(application_modules):
    from app.core.config import app_settings

    assert "*" not in app_settings.allowed_hosts


def test_security_headers_on_health_and_root(client):
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.headers.get("x-content-type-options") == "nosniff"
    assert health.headers.get("x-frame-options") == "DENY"
    assert health.headers.get("referrer-policy") == "no-referrer"
    assert health.headers.get("cache-control") == "no-store"

    root = client.get("/")
    assert root.status_code == 200
    assert root.headers.get("x-content-type-options") == "nosniff"
    assert root.headers.get("x-frame-options") == "DENY"
    assert root.headers.get("referrer-policy") == "no-referrer"
    assert "non-clinical" in root.json()["description"].lower()


def test_global_exception_handler_returns_utc_iso_timestamp(
    application_modules, service, monkeypatch
):
    def boom():
        raise RuntimeError("SECRET_BOOM")

    monkeypatch.setattr(service, "get_model_health_status", boom)
    app = application_modules["main"].create_application()
    with TestClient(
        app, base_url="http://localhost", raise_server_exceptions=False
    ) as test_client:
        resp = test_client.get("/api/v1/health")
    assert resp.status_code == 500
    assert "SECRET_BOOM" not in resp.text
    assert resp.headers.get("x-content-type-options") == "nosniff"
    assert resp.headers.get("x-frame-options") == "DENY"
    assert resp.headers.get("referrer-policy") == "no-referrer"
    assert resp.headers.get("cache-control") == "no-store"
    parsed = datetime.fromisoformat(resp.json()["timestamp"])
    assert parsed.tzinfo is not None
    assert parsed.utcoffset() == timedelta(0)


def test_model_status_after_lifespan_initialization(client, service):
    resp = client.get("/api/v1/model-status")
    assert resp.status_code == 200
    assert resp.json()["is_model_healthy"] is True
    assert service.predictor.load_calls == 1
    assert service.predictor.training_calls == 0


def test_readiness_tracks_model_availability(client, service):
    assert client.get("/api/v1/ready").status_code == 200
    assert client.get("/api/v1/ready").json()["ready"] is True
    service.is_model_loaded = False
    assert client.get("/api/v1/ready").json()["ready"] is False


def test_health_endpoints_return_utc_iso_timestamps(client):
    for path in ("/api/v1/health", "/api/v1/ready", "/api/v1/live"):
        resp = client.get(path)
        assert resp.status_code == 200
        parsed = datetime.fromisoformat(resp.json()["timestamp"])
        assert parsed.tzinfo is not None
        assert parsed.utcoffset() == timedelta(0)
