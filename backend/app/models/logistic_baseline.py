"""Small scikit-learn baseline: preprocessing and logistic regression in one pipeline.

Research prototype only, not for medical diagnosis or treatment. Importing this
module needs the packages in requirements-ml.txt, so the API imports it lazily.
"""

import hashlib
import hmac
import io
import json
import math
import os
from pathlib import Path
from typing import Any, Dict, Optional
import zipfile

from loguru import logger
import numpy as np
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
import skops.io as sio

from .schemas import RISK_DECISION_THRESHOLD, classify_risk_level

MODEL_FILENAME = "heart_disease_baseline.skops"
METADATA_FILENAME = "model_metadata.json"
PREPROCESSING_VERSION = "3.0.0-sklearn-pipeline"
MAX_MODEL_BYTES = 5 * 1024 * 1024
MAX_UNPACKED_BYTES = 20 * 1024 * 1024
MAX_ARCHIVE_MEMBERS = 64
MAX_METADATA_BYTES = 64 * 1024

# Column order of the UCI Cleveland file. Training and serving both use it.
FEATURE_NAMES = (
    "age",
    "sex",
    "cp",
    "trestbps",
    "chol",
    "fbs",
    "restecg",
    "thalach",
    "exang",
    "oldpeak",
    "slope",
    "ca",
    "thal",
)
NUMERIC_FEATURES = ("age", "trestbps", "chol", "thalach", "oldpeak")
CATEGORICAL_FEATURES = ("sex", "cp", "fbs", "restecg", "exang", "slope", "ca", "thal")

# Fixed on purpose: never fill this from the types that a model file asks for.
TRUSTED_TYPES = ("numpy.dtype",)


def build_pipeline() -> Pipeline:
    """Return an unfitted pipeline, so every fit learns preprocessing and model together."""
    numeric = Pipeline(
        [("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())]
    )
    categorical = Pipeline(
        [
            ("impute", SimpleImputer(strategy="most_frequent")),
            ("encode", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    preprocess = ColumnTransformer(
        [
            ("numeric", numeric, [FEATURE_NAMES.index(n) for n in NUMERIC_FEATURES]),
            (
                "categorical",
                categorical,
                [FEATURE_NAMES.index(n) for n in CATEGORICAL_FEATURES],
            ),
        ]
    )
    return Pipeline(
        [("preprocess", preprocess), ("model", LogisticRegression(max_iter=1000))]
    )


def save_artifact(
    pipeline: Pipeline, metadata: Dict[str, Any], directory: Path
) -> Dict[str, Any]:
    """Write the model file, then the metadata that describes exactly that file."""
    directory.mkdir(parents=True, exist_ok=True)
    payload = sio.dumps(pipeline)
    complete = {
        **metadata,
        "preprocessing_version": PREPROCESSING_VERSION,
        "feature_names": list(FEATURE_NAMES),
        "sklearn_version": sklearn.__version__,
        "artifact_sha256": hashlib.sha256(payload).hexdigest(),
    }
    encoded = (json.dumps(complete, indent=2) + "\n").encode("utf-8")
    for name, content in ((MODEL_FILENAME, payload), (METADATA_FILENAME, encoded)):
        partial = directory / f"{name}.partial"
        partial.write_bytes(content)
        os.replace(partial, directory / name)
    return complete


def _read_limited(path: Path, limit: int) -> bytes:
    with path.open("rb") as stream:
        content = stream.read(limit + 1)
    if len(content) > limit:
        raise ValueError(f"{path.name} is larger than {limit} bytes")
    return content


def _reject_json_constant(token: str) -> None:
    raise ValueError(f"Non-standard JSON constant not allowed in metadata: {token}")


class LogisticBaselinePredictor:
    """Load a trained baseline and score one record at a time. It never trains."""

    def __init__(self, model_directory: Optional[str] = None):
        self.model_directory = model_directory
        self.pipeline: Optional[Pipeline] = None
        self.model_metadata: Dict[str, Any] = {}

    def load_model(self) -> None:
        """Load the model only if its metadata matches this code and the file's bytes."""
        self.pipeline = None
        self.model_metadata = {}
        if self.model_directory is None:
            from ..core.config import app_settings

            self.model_directory = app_settings.model_path
        directory = Path(self.model_directory)

        metadata = json.loads(
            _read_limited(directory / METADATA_FILENAME, MAX_METADATA_BYTES),
            parse_constant=_reject_json_constant,
        )
        if not isinstance(metadata, dict):
            raise ValueError("Model metadata must be a JSON object")
        expected = {
            "preprocessing_version": PREPROCESSING_VERSION,
            "feature_names": list(FEATURE_NAMES),
            "sklearn_version": sklearn.__version__,
        }
        for key, value in expected.items():
            if metadata.get(key) != value:
                logger.warning("Model metadata does not match this API: {}", key)
                raise ValueError(f"Model metadata mismatch: {key}")

        payload = _read_limited(directory / MODEL_FILENAME, MAX_MODEL_BYTES)
        recorded = metadata.get("artifact_sha256")
        # This catches a damaged or swapped file, not someone who edits both files.
        if not isinstance(recorded, str) or not hmac.compare_digest(
            hashlib.sha256(payload).hexdigest().encode(), recorded.encode()
        ):
            logger.warning("Model file does not match the SHA-256 in its metadata")
            raise ValueError("Model file SHA-256 mismatch")

        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            members = archive.infolist()
            if len(members) > MAX_ARCHIVE_MEMBERS:
                raise ValueError("Model archive contains too many members")
            unpacked = sum(entry.file_size for entry in members)
        if unpacked > MAX_UNPACKED_BYTES:
            raise ValueError("Model file is too large once unpacked")
        pipeline = sio.loads(payload, trusted=list(TRUSTED_TYPES))
        if (
            not isinstance(pipeline, Pipeline)
            or not hasattr(pipeline, "predict_proba")
            or list(pipeline.classes_) != [0, 1]
            or pipeline.n_features_in_ != len(FEATURE_NAMES)
        ):
            raise ValueError("Model file does not hold the expected pipeline")

        self.pipeline = pipeline
        self.model_metadata = metadata

    def predict_heart_disease_risk(
        self, patient_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Score one record. Values are looked up by name, so input order is irrelevant."""
        if self.pipeline is None:
            raise ValueError("Model not loaded")
        values = []
        for name in FEATURE_NAMES:
            value = float(patient_data[name])
            if not math.isfinite(value):
                raise ValueError(f"Feature {name!r} must be finite")
            values.append(value)
        row = np.array([values])
        probability = float(self.pipeline.predict_proba(row)[0, 1])
        return {
            "has_heart_disease_risk": probability > RISK_DECISION_THRESHOLD,
            "risk_probability": probability,
            "risk_level": classify_risk_level(probability),
            "confidence_score": max(probability, 1 - probability),
        }
