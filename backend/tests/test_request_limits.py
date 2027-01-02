"""Request-size, validation-response, and route-surface limits."""

import json

import pytest

PREDICT = "/api/v1/predict"
JSON_HEADERS = {"Content-Type": "application/json"}


@pytest.fixture
def limit(application_modules):
    # Imported here so collection never loads settings from the checkout.
    from app.core.request_limits import MAX_REQUEST_BODY_BYTES

    return MAX_REQUEST_BODY_BYTES


def _padded_body(patient_data, size):
    body = json.dumps({"patient_data": patient_data}).encode()
    assert len(body) <= size
    return body + b" " * (size - len(body))


def _chunks(body, chunk_size=4096):
    for start in range(0, len(body), chunk_size):
        yield body[start : start + chunk_size]


@pytest.mark.parametrize("streamed", [False, True])
def test_body_at_limit_is_processed(client, patient_data, limit, streamed):
    body = _padded_body(patient_data, limit)
    content = _chunks(body) if streamed else body
    resp = client.post(PREDICT, content=content, headers=JSON_HEADERS)
    assert resp.status_code == 200
    assert resp.json()["risk_probability"] == 0.25


@pytest.mark.parametrize("streamed", [False, True])
def test_body_over_limit_returns_413(client, service, patient_data, limit, streamed):
    body = _padded_body(patient_data, limit + 1)
    content = _chunks(body) if streamed else body
    resp = client.post(
        PREDICT,
        content=content,
        headers={**JSON_HEADERS, "Origin": "http://localhost:5173"},
    )
    assert resp.status_code == 413
    assert resp.json() == {"detail": "Request body too large"}
    assert resp.headers["x-content-type-options"] == "nosniff"
    assert resp.headers["cache-control"] == "no-store"
    assert resp.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert service.predictor.prediction_inputs == []


def test_validation_response_lists_at_most_twenty_errors(client, patient_data):
    payload = {"patient_data": patient_data}
    payload.update({f"extra_{index}": 0 for index in range(50)})
    resp = client.post(PREDICT, json=payload)
    assert resp.status_code == 422
    detail = resp.json()["detail"]
    assert len(detail) == 20
    assert all(set(error) == {"loc", "msg", "type"} for error in detail)


def test_validation_response_keeps_every_missing_field(client, patient_data):
    resp = client.post(PREDICT, json={"patient_data": {}})
    assert resp.status_code == 422
    missing = {error["loc"][-1] for error in resp.json()["detail"]}
    assert missing == set(patient_data)


def test_only_predict_accepts_post(client, service):
    paths = client.get("/openapi.json").json()["paths"]
    posts = [path for path, methods in paths.items() if "post" in methods]
    assert posts == [PREDICT]
    assert client.post("/api/v1/retrain-model").status_code == 404
    assert service.predictor.training_calls == 0


async def _run_limit_middleware(middleware, headers, chunks):
    messages = []
    sent_chunks = iter(
        [
            {"type": "http.request", "body": chunk, "more_body": i < len(chunks) - 1}
            for i, chunk in enumerate(chunks)
        ]
    )

    async def receive():
        return next(
            sent_chunks, {"type": "http.request", "body": b"", "more_body": False}
        )

    async def send(message):
        messages.append(message)

    scope = {
        "type": "http",
        "method": "POST",
        "path": PREDICT,
        "headers": headers,
    }
    await middleware(scope, receive, send)
    start = next(msg for msg in messages if msg["type"] == "http.response.start")
    body = b"".join(
        msg.get("body", b"") for msg in messages if msg["type"] == "http.response.body"
    )
    return start["status"], json.loads(body)


@pytest.mark.parametrize(
    "raw_headers",
    [
        [(b"content-length", b"abc")],
        [(b"content-length", b" 10")],
        [(b"content-length", b"10 ")],
        [(b"content-length", b"+10")],
        [(b"content-length", b"10.5")],
        [(b"content-length", b"")],
        [(b"content-length", b"-1")],
        [(b"content-length", b"1" * 11)],
        [(b"content-length", b"9" * 11)],
        [(b"content-length", b"10"), (b"content-length", b"20")],
        [(b"content-length", b"100000"), (b"content-length", b"abc")],
    ],
)
def test_invalid_content_length_returns_400(application_modules, raw_headers):
    import asyncio
    from app.core.request_limits import (
        MAX_REQUEST_BODY_BYTES,
        RequestBodyLimitMiddleware,
    )

    called = False

    async def downstream(_scope, _receive, _send):
        nonlocal called
        called = True

    middleware = RequestBodyLimitMiddleware(
        downstream, max_bytes=MAX_REQUEST_BODY_BYTES
    )
    status, payload = asyncio.run(
        _run_limit_middleware(middleware, raw_headers, [b"{}"])
    )
    assert status == 400
    assert "detail" in payload
    assert called is False


def test_duplicate_identical_content_length_is_allowed(application_modules):
    import asyncio
    from starlette.responses import JSONResponse
    from app.core.request_limits import RequestBodyLimitMiddleware

    async def downstream(scope, receive, send):
        await JSONResponse({"ok": True})(scope, receive, send)

    middleware = RequestBodyLimitMiddleware(downstream, max_bytes=64)
    status, payload = asyncio.run(
        _run_limit_middleware(
            middleware,
            [(b"content-length", b"2"), (b"content-length", b"2")],
            [b"{}"],
        )
    )
    assert status == 200
    assert payload == {"ok": True}


def test_conflicting_content_length_and_transfer_encoding_returns_400(
    application_modules,
):
    import asyncio
    from app.core.request_limits import RequestBodyLimitMiddleware

    async def downstream(_scope, _receive, _send):
        raise AssertionError("downstream must not run")

    middleware = RequestBodyLimitMiddleware(downstream, max_bytes=16)
    status, payload = asyncio.run(
        _run_limit_middleware(
            middleware,
            [(b"content-length", b"2"), (b"transfer-encoding", b"chunked")],
            [b"{}"],
        )
    )
    assert status == 400
    assert payload == {"detail": "Conflicting framing headers"}


def test_oversized_chunks_return_413_without_buffering(
    application_modules, monkeypatch
):
    import asyncio
    from app.core import request_limits

    class TrackingByteArray(bytearray):
        def __iadd__(self, other):
            if len(self) + len(other) > 16:
                raise AssertionError("buffered chunk past max_bytes")
            return super().__iadd__(other)

    monkeypatch.setattr(request_limits, "bytearray", TrackingByteArray, raising=False)
    called = False

    async def downstream(_scope, _receive, _send):
        nonlocal called
        called = True

    middleware = request_limits.RequestBodyLimitMiddleware(downstream, max_bytes=16)
    status, payload = asyncio.run(
        _run_limit_middleware(middleware, [], [b"x" * 10, b"y" * 7])
    )
    assert status == 413
    assert payload == {"detail": "Request body too large"}
    assert called is False
