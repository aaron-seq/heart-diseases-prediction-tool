import asyncio

import pytest
from loguru import logger
from pydantic import ValidationError


def test_prediction_validation_error(client):
    resp = client.post("/api/v1/predict", json={"age": 50})
    assert resp.status_code == 422


def test_prediction_happy_path(client, service, patient_data):
    resp = client.post("/api/v1/predict", json={"patient_data": patient_data})
    assert resp.status_code == 200
    body = resp.json()
    assert body["risk_probability"] == 0.25
    assert body["has_heart_disease_risk"] is False
    assert body["risk_level"] == "Low Risk"
    assert body["confidence_score"] == 0.75
    assert body["primary_risk_factors"] == []
    assert body["protective_factors"] == []
    assert body["lifestyle_recommendations"] == []
    assert body["medical_recommendations"] == []
    assert service.predictor.prediction_inputs == [
        {
            "age": 55,
            "sex": 1,
            "cp": 4,
            "trestbps": 130,
            "chol": 245,
            "fbs": 0,
            "restecg": 0,
            "thalach": 150,
            "exang": 0,
            "oldpeak": 1.0,
            "slope": 1,
            "ca": 0,
            "thal": 3,
        }
    ]
    assert service.total_predictions == 1
    assert service.predictor.load_calls == 1
    assert service.predictor.training_calls == 0


@pytest.mark.parametrize("prob", [0.25, 0.30, 0.40, 0.50, 0.70, 0.85])
def test_prediction_returns_empty_recommendations_across_probabilities(
    client, service, patient_data, monkeypatch, prob
):
    risk_level = (
        "Low Risk" if prob < 0.3 else ("Moderate Risk" if prob < 0.7 else "High Risk")
    )
    monkeypatch.setattr(
        service.predictor,
        "predict_heart_disease_risk",
        lambda _data: {
            "has_heart_disease_risk": prob > 0.5,
            "risk_probability": prob,
            "risk_level": risk_level,
            "confidence_score": max(prob, 1 - prob),
        },
    )
    resp = client.post("/api/v1/predict", json={"patient_data": patient_data})
    assert resp.status_code == 200
    body = resp.json()
    assert body["lifestyle_recommendations"] == []
    assert body["medical_recommendations"] == []


def test_prediction_internal_error_hides_details(
    client, service, patient_data, monkeypatch
):
    async def fail_predict(_patient_data):
        raise RuntimeError("SECRET_INTERNAL_DETAIL")

    monkeypatch.setattr(service, "predict_heart_disease", fail_predict)
    resp = client.post("/api/v1/predict", json={"patient_data": patient_data})
    assert resp.status_code == 500
    assert "SECRET_INTERNAL_DETAIL" not in resp.text
    assert resp.json()["detail"] == "Prediction failed"


def test_log_prediction_request_omits_patient_and_result_fields(application_modules):
    messages = []
    sink_id = logger.add(lambda msg: messages.append(str(msg)), level="INFO")
    try:
        asyncio.run(application_modules["prediction"].log_prediction_request())
    finally:
        logger.remove(sink_id)

    joined = "\n".join(messages)
    assert "PREDICTION_LOG" in joined
    for forbidden in ("Age=", "Sex=", "Risk=", "Level="):
        assert forbidden not in joined


def test_schema_openapi_bounds_and_extra_forbid(client, patient_data):
    from app.models.schemas import PatientHealthData

    openapi = client.get("/openapi.json").json()
    schemas = openapi["components"]["schemas"]
    patient_props = schemas["PatientHealthData"]["properties"]
    assert patient_props["age"]["minimum"] == 18
    assert patient_props["age"]["maximum"] == 100
    assert patient_props["resting_blood_pressure"]["minimum"] == 90
    assert patient_props["resting_blood_pressure"]["maximum"] == 200
    assert patient_props["major_vessels_colored"]["minimum"] == 0
    assert patient_props["major_vessels_colored"]["maximum"] == 3
    assert (
        schemas["PredictionRequest"]["properties"]["explain_prediction"]["default"]
        is False
    )

    for field, bad_val in (
        ("major_vessels_colored", 4),
        ("age", 17),
        ("age", 101),
        ("resting_blood_pressure", 89),
        ("resting_blood_pressure", 201),
    ):
        payload = dict(patient_data, **{field: bad_val})
        assert (
            client.post("/api/v1/predict", json={"patient_data": payload}).status_code
            == 422
        )

    for extra_key, extra_val in (("name", "Jane"), ("ssn", "000-00-0000")):
        payload = dict(patient_data, **{extra_key: extra_val})
        assert (
            client.post("/api/v1/predict", json={"patient_data": payload}).status_code
            == 422
        )

    assert (
        client.post(
            "/api/v1/predict", json={"patient_data": patient_data, "extra": 1}
        ).status_code
        == 422
    )

    for bad_float in (float("nan"), float("inf"), float("-inf")):
        payload = dict(patient_data, st_depression_exercise=bad_float)
        with pytest.raises(ValidationError):
            PatientHealthData(**payload)

    # Raw HTTP non-RFC-8259 JSON floats must return sanitized 422 (never 500) with headers.
    for token in ("NaN", "Infinity", "-Infinity"):
        raw = (
            '{"patient_data":{"age":55,"is_male":true,'
            '"chest_pain_type":"typical_angina","resting_blood_pressure":130,'
            '"serum_cholesterol":245,"fasting_blood_sugar_over_120":false,'
            '"resting_ecg_results":"normal","maximum_heart_rate_achieved":150,'
            '"exercise_induced_angina":false,'
            f'"st_depression_exercise":{token},'
            '"st_slope_peak_exercise":"upsloping","major_vessels_colored":0,'
            '"thalassemia_type":"normal"}}'
        ).encode("utf-8")
        resp = client.post(
            "/api/v1/predict",
            content=raw,
            headers={"content-type": "application/json"},
        )
        assert resp.status_code == 422
        assert resp.headers.get("x-content-type-options") == "nosniff"
        assert resp.headers.get("cache-control") == "no-store"
        for err in resp.json()["detail"]:
            assert "input" not in err

    from app.models.schemas import classify_risk_level

    for bad_prob in (float("nan"), float("inf"), float("-inf")):
        with pytest.raises(ValueError):
            classify_risk_level(bad_prob)


def test_response_and_health_schema_constraints(application_modules):
    from app.models.schemas import (
        APIHealthResponse,
        HeartDiseaseRiskPrediction,
        ModelHealthStatus,
    )

    with pytest.raises(ValidationError):
        ModelHealthStatus(
            is_model_healthy=True,
            model_version="v1",
            last_training_date="2026-01-01T00:00:00+00:00",
            model_accuracy=0.9,
            total_predictions_made=-1,
            average_response_time_ms=1.0,
        )
    for bad_ms in (-0.1, float("nan"), float("inf")):
        with pytest.raises(ValidationError):
            ModelHealthStatus(
                is_model_healthy=True,
                model_version="v1",
                last_training_date="2026-01-01T00:00:00+00:00",
                model_accuracy=0.9,
                total_predictions_made=0,
                average_response_time_ms=bad_ms,
            )

    with pytest.raises(ValidationError):
        HeartDiseaseRiskPrediction(
            has_heart_disease_risk=False,
            risk_probability=0.2,
            risk_level="Low\nFAKE",
            confidence_score=0.8,
        )

    valid_status = ModelHealthStatus(
        is_model_healthy=False,
        model_version="unknown",
        last_training_date="unknown",
        model_accuracy=0.0,
        total_predictions_made=0,
        average_response_time_ms=0.0,
    )
    with pytest.raises(ValidationError):
        APIHealthResponse(
            status="weird",
            timestamp="2026-01-01T00:00:00+00:00",
            version="2.0.0",
            model_status=valid_status,
        )


def test_enum_mappings_all_non_default_values_and_booleans(
    service, application_modules
):
    from app.models.schemas import PatientHealthData

    cases = [
        ("atypical_angina", "st_t_abnormality", "flat", "fixed_defect", (3, 1, 2, 6)),
        (
            "non_anginal_pain",
            "left_ventricular_hypertrophy",
            "downsloping",
            "reversible_defect",
            (2, 2, 3, 7),
        ),
        ("asymptomatic", "normal", "upsloping", "normal", (1, 0, 1, 3)),
        ("typical_angina", "normal", "upsloping", "normal", (4, 0, 1, 3)),
    ]
    for cp, ecg, slope, thal, expected in cases:
        patient = PatientHealthData(
            age=60,
            is_male=False,
            chest_pain_type=cp,
            resting_blood_pressure=140,
            serum_cholesterol=250,
            fasting_blood_sugar_over_120=True,
            resting_ecg_results=ecg,
            maximum_heart_rate_achieved=130,
            exercise_induced_angina=True,
            st_depression_exercise=2.0,
            st_slope_peak_exercise=slope,
            major_vessels_colored=3,
            thalassemia_type=thal,
        )
        mapped = service._convert_patient_data_to_dict(patient)
        assert mapped["sex"] == 0
        assert mapped["fbs"] == 1
        assert mapped["exang"] == 1
        assert (
            mapped["cp"],
            mapped["restecg"],
            mapped["slope"],
            mapped["thal"],
        ) == expected

    for fn in (
        service._map_chest_pain_type,
        service._map_resting_ecg_type,
        service._map_slope_type,
        service._map_thalassemia_type,
    ):
        with pytest.raises((KeyError, ValueError)):
            fn("invalid_enum_value")


def test_flat_payload_is_rejected(client, service, patient_data):
    resp = client.post("/api/v1/predict", json=patient_data)
    assert resp.status_code == 422
    assert service.predictor.prediction_inputs == []


def test_prediction_when_model_unavailable(client, service, patient_data):
    service.is_model_loaded = False
    resp = client.post("/api/v1/predict", json={"patient_data": patient_data})
    assert resp.status_code == 503
    assert service.predictor.prediction_inputs == []


@pytest.mark.parametrize("bad_bool", [True, False])
def test_major_vessels_colored_rejects_booleans(
    client, service, patient_data, bad_bool
):
    from app.models.schemas import PatientHealthData

    payload = dict(patient_data, major_vessels_colored=bad_bool)
    with pytest.raises(ValidationError):
        PatientHealthData(**payload)
    resp = client.post("/api/v1/predict", json={"patient_data": payload})
    assert resp.status_code == 422
    assert service.predictor.prediction_inputs == []


def test_explain_prediction_true_is_ignored_and_recommendations_stay_empty(
    client, service, patient_data
):
    resp = client.post(
        "/api/v1/predict",
        json={"patient_data": patient_data, "explain_prediction": True},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["primary_risk_factors"] == []
    assert body["protective_factors"] == []
    assert body["lifestyle_recommendations"] == []
    assert body["medical_recommendations"] == []
    assert len(service.predictor.prediction_inputs) == 1
