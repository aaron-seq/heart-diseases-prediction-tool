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
