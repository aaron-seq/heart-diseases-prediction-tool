"""The real scikit-learn pipeline, trained on made-up rows. No downloads.

These tests check the wiring between training, the saved file, and the API. The
data is random, so they say nothing about accuracy on real patients.
"""

import hashlib
import json
import random

from fastapi.testclient import TestClient
import pytest

np = pytest.importorskip("numpy")
selection = pytest.importorskip("sklearn.model_selection")
sio = pytest.importorskip("skops.io")

RepeatedStratifiedKFold = selection.RepeatedStratifiedKFold
train_test_split = selection.train_test_split

CHOICES = {
    "sex": (0, 1),
    "cp": (1, 2, 3, 4),
    "fbs": (0, 1),
    "restecg": (0, 1, 2),
    "exang": (0, 1),
    "slope": (1, 2, 3),
    "ca": (0, 1, 2, 3),
    "thal": (3, 6, 7),
}
RANGES = {
    "age": (29, 77),
    "trestbps": (94, 200),
    "chol": (126, 564),
    "thalach": (71, 202),
    "oldpeak": (0, 6),
}


@pytest.fixture(scope="module")
def baseline(application_modules):
    # Imported through the isolated app modules, so checkout settings are never read.
    from app.models import logistic_baseline

    return logistic_baseline


@pytest.fixture(scope="module")
def training(baseline):
    from scripts import train_baseline

    return train_baseline


@pytest.fixture(scope="module")
def dataset(baseline, training):
    rng = random.Random(7)
    lines = []
    for index in range(240):
        row = {name: rng.choice(values) for name, values in CHOICES.items()}
        row.update({name: rng.randint(*limits) for name, limits in RANGES.items()})
        score = row["ca"] + 2 * (row["thal"] == 7) + rng.random() * 2
        cells = [str(float(row[name])) for name in baseline.FEATURE_NAMES]
        if index % 40 == 0:
            cells[baseline.FEATURE_NAMES.index("ca")] = "?"
        lines.append(",".join(cells + [str(rng.randint(1, 4) if score > 3 else 0)]))
    return training.parse_dataset(("\n".join(lines) + "\n").encode())


@pytest.fixture(scope="module")
def trained(tmp_path_factory, training, dataset):
    directory = tmp_path_factory.mktemp("baseline")
    metadata = training.train(*dataset, directory, "synthetic", repeats=1)
    return directory, metadata


@pytest.fixture
def artifact(trained, tmp_path):
    """A private copy that a test may damage."""
    for source in trained[0].iterdir():
        (tmp_path / source.name).write_bytes(source.read_bytes())
    return tmp_path


def rewrite_metadata(baseline, directory, **changes):
    path = directory / baseline.METADATA_FILENAME
    path.write_text(json.dumps({**json.loads(path.read_text()), **changes}))


def test_parse_dataset_handles_missing_values_and_target(training):
    row = "63.0,1.0,1.0,145.0,233.0,1.0,2.0,150.0,0.0,2.3,3.0,?,6.0,"
    features, target = training.parse_dataset(f"{row}0\n{row}3\n".encode())
    assert features.shape == (2, 13)
    assert np.isnan(features[0, 11]) and features[0, 0] == 63
    assert target.tolist() == [0, 1]


@pytest.mark.parametrize("payload", [b"", b"1,2,3\n", b"1," * 13 + b"?\n"])
def test_parse_dataset_rejects_bad_rows(training, payload):
    with pytest.raises(ValueError):
        training.parse_dataset(payload)


def test_held_out_rows_cannot_change_fitted_preprocessing(
    baseline, training, dataset, tmp_path
):
    features, target = dataset
    _, held_out = train_test_split(
        np.arange(len(target)),
        test_size=0.2,
        random_state=training.SEED,
        stratify=target,
    )
    changed = features.copy()
    changed[held_out, baseline.FEATURE_NAMES.index("chol")] = 1e6

    means = []
    for name, table in (("original", features), ("changed", changed)):
        training.train(table, target, tmp_path / name, "synthetic", repeats=1)
        predictor = baseline.LogisticBaselinePredictor(str(tmp_path / name))
        predictor.load_model()
        preprocess = predictor.pipeline.named_steps["preprocess"]
        scaler = preprocess.named_transformers_["numeric"].named_steps["scale"]
        means.append(scaler.mean_)
    np.testing.assert_array_equal(*means)


def test_saved_accuracy_comes_from_the_held_out_rows(
    baseline, training, dataset, trained
):
    features, target = dataset
    _, test_x, _, test_y = train_test_split(
        features, target, test_size=0.2, random_state=training.SEED, stratify=target
    )
    predictor = baseline.LogisticBaselinePredictor(str(trained[0]))
    predictor.load_model()
    correct = predictor.pipeline.predict(test_x) == test_y
    assert trained[1]["test_rows"] == len(test_y) == 48
    assert trained[1]["test_accuracy"] == pytest.approx(correct.mean())
    assert trained[1]["test_accuracy"] != predictor.pipeline.score(features, target)


def test_cross_validation_refits_everything_inside_each_fold(training, dataset):
    """Recompute the scores by hand, fold by fold, from raw rows."""
    features, target = dataset
    folds = RepeatedStratifiedKFold(n_splits=5, n_repeats=1, random_state=training.SEED)
    accuracy, roc_auc, brier = [], [], []
    for train_rows, test_rows in folds.split(features, target):
        fitted = training.build_pipeline().fit(features[train_rows], target[train_rows])
        scores = fitted.predict_proba(features[test_rows])[:, 1]
        actual = target[test_rows]
        positive, negative = scores[actual == 1], scores[actual == 0]
        accuracy.append(((scores > 0.5) == actual).mean())
        roc_auc.append((positive[:, None] > negative[None, :]).mean())
        brier.append(((scores - actual) ** 2).mean())
    reported = training.evaluate(features, target, repeats=1)
    assert reported["accuracy"]["mean"] == pytest.approx(np.mean(accuracy), abs=1e-4)
    assert reported["roc_auc"]["mean"] == pytest.approx(np.mean(roc_auc), abs=1e-4)
    assert reported["brier"]["mean"] == pytest.approx(np.mean(brier), abs=1e-4)


def test_every_feature_is_used_once(baseline):
    used = baseline.NUMERIC_FEATURES + baseline.CATEGORICAL_FEATURES
    assert sorted(used) == sorted(baseline.FEATURE_NAMES)


def test_saved_model_needs_only_the_fixed_trusted_types(baseline, trained):
    payload = (trained[0] / baseline.MODEL_FILENAME).read_bytes()
    assert set(sio.get_untrusted_types(data=payload)) <= set(baseline.TRUSTED_TYPES)


def test_api_prediction_matches_the_training_pipeline(
    application_modules, baseline, trained, patient_data, monkeypatch
):
    directory, metadata = trained
    service = application_modules["service"].HeartDiseaseMLService(
        baseline.LogisticBaselinePredictor(str(directory))
    )
    for name in ("main", "prediction", "health"):
        monkeypatch.setattr(application_modules[name], "ml_service", service)
    with TestClient(
        application_modules["main"].create_application(), base_url="http://localhost"
    ) as client:
        assert client.get("/api/v1/ready").status_code == 200
        status = client.get("/api/v1/model-status").json()
        assert status["model_version"] == metadata["model_version"]
        assert status["model_accuracy"] == metadata["test_accuracy"]

        # examples/prediction-request.json, written by hand in the dataset's coding.
        reference = sio.loads(
            (directory / baseline.MODEL_FILENAME).read_bytes(),
            trusted=list(baseline.TRUSTED_TYPES),
        )
        rows = {
            "typical_angina": [55, 1, 4, 130, 245, 0, 0, 150, 0, 1.0, 1, 0, 3],
            "asymptomatic": [55, 1, 1, 130, 245, 0, 0, 150, 0, 1.0, 1, 3, 7],
        }
        flags = set()
        for chest_pain_type, row in rows.items():
            patient = {**patient_data, "chest_pain_type": chest_pain_type}
            if row[-1] == 7:
                patient["major_vessels_colored"] = 3
                patient["thalassemia_type"] = "reversible_defect"
            response = client.post("/api/v1/predict", json={"patient_data": patient})
            assert response.status_code == 200
            expected = reference.predict_proba(np.array([row], dtype=float))[0, 1]
            body = response.json()
            assert body["risk_probability"] == pytest.approx(expected, abs=1e-12)
            assert body["has_heart_disease_risk"] is bool(expected > 0.5)
            flags.add(body["has_heart_disease_risk"])
        assert flags == {True, False}


def test_input_order_does_not_matter(baseline, trained):
    predictor = baseline.LogisticBaselinePredictor(str(trained[0]))
    predictor.load_model()
    values = [55, 1, 1, 130, 245, 0, 0, 150, 0, 1.0, 1, 0, 3]
    record = dict(zip(baseline.FEATURE_NAMES, values))
    shuffled = dict(reversed(record.items()))
    assert predictor.predict_heart_disease_risk(
        record
    ) == predictor.predict_heart_disease_risk(shuffled)


@pytest.mark.parametrize(
    "changes",
    [
        {"preprocessing_version": "2.0.0-explicit-categorical"},
        {"sklearn_version": "0.0.1"},
        {"feature_names": ["age"]},
        {"artifact_sha256": "0" * 64},
        {"artifact_sha256": None},
    ],
)
def test_mismatched_metadata_is_rejected(baseline, artifact, changes):
    rewrite_metadata(baseline, artifact, **changes)
    predictor = baseline.LogisticBaselinePredictor(str(artifact))
    with pytest.raises(ValueError):
        predictor.load_model()
    assert predictor.pipeline is None and predictor.model_metadata == {}


def test_changed_model_file_is_rejected_before_it_is_parsed(
    baseline, artifact, monkeypatch
):
    path = artifact / baseline.MODEL_FILENAME
    path.write_bytes(path.read_bytes() + b"x")
    monkeypatch.setattr(baseline.sio, "loads", lambda *a, **k: pytest.fail("parsed"))
    with pytest.raises(ValueError, match="SHA-256"):
        baseline.LogisticBaselinePredictor(str(artifact)).load_model()


def test_failed_reload_drops_the_previous_model(baseline, artifact):
    predictor = baseline.LogisticBaselinePredictor(str(artifact))
    predictor.load_model()
    (artifact / baseline.MODEL_FILENAME).unlink()
    with pytest.raises(FileNotFoundError):
        predictor.load_model()
    with pytest.raises(ValueError, match="not loaded"):
        predictor.predict_heart_disease_risk({})


def test_model_file_asking_for_other_types_is_rejected(baseline, artifact):
    from sklearn.linear_model import LogisticRegression

    class Unexpected(LogisticRegression):
        pass

    Unexpected.__module__ = "not_installed"
    payload = sio.dumps(Unexpected())
    (artifact / baseline.MODEL_FILENAME).write_bytes(payload)
    rewrite_metadata(
        baseline, artifact, artifact_sha256=hashlib.sha256(payload).hexdigest()
    )
    with pytest.raises(Exception, match="[Uu]ntrusted"):
        baseline.LogisticBaselinePredictor(str(artifact)).load_model()


def test_model_file_that_unpacks_too_large_is_rejected(baseline, artifact, monkeypatch):
    monkeypatch.setattr(baseline, "MAX_UNPACKED_BYTES", 1000)
    with pytest.raises(ValueError, match="unpacked"):
        baseline.LogisticBaselinePredictor(str(artifact)).load_model()


def test_oversized_model_file_is_rejected(baseline, artifact, monkeypatch):
    monkeypatch.setattr(baseline, "MAX_MODEL_BYTES", 10)
    with pytest.raises(ValueError, match="larger than"):
        baseline.LogisticBaselinePredictor(str(artifact)).load_model()


def test_model_archive_with_too_many_members_is_rejected(baseline, artifact):
    import io
    import zipfile

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as archive:
        for i in range(65):
            archive.writestr(f"entry_{i}.bin", b"x")
    payload = buf.getvalue()
    (artifact / baseline.MODEL_FILENAME).write_bytes(payload)
    rewrite_metadata(
        baseline, artifact, artifact_sha256=hashlib.sha256(payload).hexdigest()
    )
    with pytest.raises(ValueError, match="members"):
        baseline.LogisticBaselinePredictor(str(artifact)).load_model()


@pytest.mark.parametrize("bad_literal", ["NaN", "Infinity", "-Infinity"])
def test_metadata_with_non_standard_json_constant_is_rejected(
    baseline, artifact, bad_literal
):
    path = artifact / baseline.METADATA_FILENAME
    meta = json.loads(path.read_text(encoding="utf-8"))
    raw = json.dumps(meta)[:-1] + f', "test_accuracy": {bad_literal}}}'
    path.write_text(raw, encoding="utf-8")
    with pytest.raises(ValueError):
        baseline.LogisticBaselinePredictor(str(artifact)).load_model()


@pytest.mark.parametrize("bad_value", [float("nan"), float("inf"), float("-inf")])
def test_direct_predict_rejects_non_finite_features(baseline, trained, bad_value):
    predictor = baseline.LogisticBaselinePredictor(str(trained[0]))
    predictor.load_model()
    values = [55, 1, 1, 130, 245, 0, 0, 150, 0, 1.0, 1, 0, 3]
    record = dict(zip(baseline.FEATURE_NAMES, values))
    record["oldpeak"] = bad_value
    with pytest.raises(ValueError, match="finite"):
        predictor.predict_heart_disease_risk(record)


@pytest.mark.parametrize("bad_target", [b"inf", b"-inf", b"nan"])
def test_parse_dataset_rejects_non_finite_target(training, bad_target):
    row = b"63.0,1.0,1.0,145.0,233.0,1.0,2.0,150.0,0.0,2.3,3.0,0.0,6.0,"
    with pytest.raises(ValueError):
        training.parse_dataset(row + bad_target + b"\n")


def test_evaluate_negates_only_negative_scorers(training, dataset, monkeypatch):
    def fake_cross_validate(*_args, **_kwargs):
        return {
            "test_roc_auc": np.array([-0.1, -0.1]),
            "test_pr_auc": np.array([0.8, 0.8]),
            "test_brier": np.array([-0.12, -0.12]),
            "test_log_loss": np.array([-0.34, -0.34]),
            "test_accuracy": np.array([0.75, 0.75]),
        }

    monkeypatch.setattr(training, "cross_validate", fake_cross_validate)
    reported = training.evaluate(*dataset, repeats=1)
    assert reported["roc_auc"]["mean"] == -0.1
    assert reported["pr_auc"]["mean"] == 0.8
    assert reported["brier"]["mean"] == 0.12
    assert reported["log_loss"]["mean"] == 0.34
    assert reported["accuracy"]["mean"] == 0.75
